"""离线核对工作台命令、预演及 HTTP 边界，不读取开发机凭据。"""
import json
import sys
from io import BytesIO
from pathlib import Path
from urllib import request
from urllib.error import HTTPError
from uuid import UUID

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nbdpsy-xiaohongshu-creator/scripts"))
import shuyingjia as cli  # noqa: E402
sys.path.pop(0)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(cli, "get_secret", lambda *a: pytest.fail("读取了真实凭据"))
    monkeypatch.setattr(request.OpenerDirector, "open", lambda *a, **kw: pytest.fail("尝试联网"))


def run(capsys, command, success=True):
    code = cli.main(command.split())
    out, err = capsys.readouterr()
    assert err == "" and "SENSITIVE" not in out
    result = json.loads(out)
    assert result["ok"] is success and (code == 0) is success
    return result


@pytest.mark.parametrize("name", ["list", "manifest"])
def test_offline_discovery(capsys, name):
    entries = run(capsys, name)["data"]["commands"]
    changes = {c["name"] for c in entries if c["requires_confirmation"]}
    assert {"publish", "cancel", "take-archive", "reply", "sync", "set-welcome"} <= changes
    assert any(c["name"] == "dashboard" for c in entries)


@pytest.mark.parametrize("command", [
    "cancel --account-id 4 --job-id 5", "take-archive --archive-id 8",
])
def test_preview_neither_network_nor_credentials(capsys, monkeypatch, command):
    monkeypatch.setattr(cli, "request", lambda *a, **kw: pytest.fail("预演发起请求"))
    assert run(capsys, command)["dry_run"]


@pytest.mark.parametrize("key", [None, "SENSITIVE\n", "SENSITIVE KEY"])
def test_missing_or_invalid_credentials(capsys, monkeypatch, key):
    monkeypatch.setattr(cli, "get_secret", lambda _: key)
    assert "NBDPSY_XHS_API_KEY" in run(capsys, "me", False)["error"]


@pytest.mark.parametrize("command", [
    "SENSITIVE", "jobs --status SENSITIVE", "job --job-id 0", "jobs --limit 101",
    "ledger --account-id 1 --offset -1", "videos --limit 0", "archives --limit 201",
    "cancel --job-id 1 --account-id 7 --account-id 8 --confirm",
    "cancel --job-id 1 --account-id 7 --conf", "take-archive --archive-id 2 --confirm=SENSITIVE",
    "take-archive --archive-id 2 --confirm --confirm",
])
def test_parse_failure_never_echoes_or_requests(capsys, command):
    assert run(capsys, command, False)["error"]


@pytest.mark.parametrize("command,path,params", [
    ("accounts", "/accounts", {}),
    ("me", "/workbench/me", {}),
    ("job --job-id 5", "/workbench/publish-jobs/5", {}),
    ("jobs --status failed --account-id 2 --limit 6", "/workbench/publish-jobs",
     {"account_id": 2, "status": "failed", "limit": 6}),
    ("notes --account-id 2", "/workbench/accounts/2/notes", {}),
    ("ledger --account-id 2 --offset 4", "/workbench/accounts/2/published-notes", {"limit": 50, "offset": 4}),
    ("interactions --account-id 2", "/workbench/accounts/2/self-interactions", {}),
    ("coverage", "/workbench/interaction-coverage", {}),
    ("archives --q 睡眠", "/workbench/content-archive", {"limit": 50, "q": "睡眠"}),
    ("videos", "/workbench/video/jobs", {"limit": 20, "offset": 0}),
    ("take-archive --archive-id 5 --confirm", "/workbench/content-archive/5", {}),
])
def test_read_routes(capsys, monkeypatch, command, path, params):
    calls = []

    def service(method, route, params=None, json=None):
        calls.append((method, route, params or {}, json))
        if route == "/workbench/publish-jobs/5":
            return {"job_id": 5, "account_id": 7}
        return {"id": 5} if route == "/workbench/content-archive/5" else {"items": []}

    monkeypatch.setattr(cli, "request", service)
    assert not run(capsys, command)["dry_run"]
    assert calls == [("GET", path, params, None)]


@pytest.mark.parametrize("job_id,account_id,check_owner,ok", [
    (5, 7, True, True), (5, 8, True, False), (5, 7.0, True, False),
    (6, 7, False, False), (5.0, 7, False, False), (5, None, False, False),
])
def test_job_receipt_must_match(capsys, monkeypatch, job_id, account_id, check_owner, ok):
    receipt = {"job_id": job_id, "account_id": account_id, "title": "笔记" if ok else "SENSITIVE"}
    monkeypatch.setattr(cli, "request", lambda *a, **kw: receipt)
    command = "job --job-id 5" + (" --account-id 7" if check_owner else "")
    run(capsys, command, ok)


def test_business_errors_are_private_even_for_http_success(capsys, monkeypatch):
    monkeypatch.setattr(cli, "get_secret", lambda key: "fake-key")
    raw = b'{"ok":false,"error":"SENSITIVE","detail":"SENSITIVE","debug":"SENSITIVE"}'
    monkeypatch.setattr(request.OpenerDirector, "open", lambda *a, **kw: BytesIO(raw))
    run(capsys, "me", False)


def test_each_publish_request_gets_a_distinct_idempotency_key(monkeypatch):
    monkeypatch.setattr(cli, "get_secret", lambda _: "SENSITIVE")
    keys = []

    def opened(opener, req, **kw):
        keys.append(req.get_header("Idempotency-key"))
        return BytesIO(b"{}")

    monkeypatch.setattr(request.OpenerDirector, "open", opened)
    cli.request("POST", "/workbench/publish-jobs", json={})
    cli.request("POST", "/workbench/publish-jobs", json={})
    cli.request("GET", "/workbench/publish-jobs")
    cli.request("POST", "/workbench/video-uploads", json={})
    assert keys[0] != keys[1] and all(UUID(key).version == 4 for key in keys[:2])
    assert keys[2:] == [None, None]


def test_video_chunk_transport(monkeypatch):
    monkeypatch.setattr(cli, "get_secret", lambda _: "SENSITIVE")
    route = "/workbench/video-uploads/" + "Ab_-" + "1" * 18 + "/chunks/0"
    chunk = b"\xff\x00\x12"

    def opened(opener, req, **kw):
        assert req.full_url == "https://xhs.nbdpsy.com/api/messages" + route + "?account_id=7"
        assert req.get_method() == "POST" and req.get_header("Authorization") == "Bearer SENSITIVE"
        assert req.get_header("Content-type") == "application/octet-stream" and req.data == chunk
        return BytesIO(b'{"index":0,"size":3,"chunk_count":1}')

    monkeypatch.setattr(request.OpenerDirector, "open", opened)
    assert cli.request("POST", route, params={"account_id": 7}, data=chunk)["size"] == len(chunk)
    for path in ("/workbench/publish-jobs", route + "?admin=1", route.replace("Ab_", "../")):
        with pytest.raises(ValueError):
            cli.request("POST", path, params={"account_id": 7}, data=chunk)


def test_job_preserves_video_and_individual_receipts(capsys, monkeypatch):
    receipt = {"job_id": 5, "account_id": 7, "media_type": "video", "applied": {
        "topics_requested": ["片段"], "topics_applied": ["片段"], "topics_failed": [],
        "mentions_requested": ["甲", "乙"], "mentions_applied": ["乙"], "mentions_failed": ["甲"],
    }}
    monkeypatch.setattr(cli, "request", lambda *a: receipt)
    assert run(capsys, "job --job-id 5 --account-id 7")["data"] == receipt


def test_archive_requires_matching_receipt(capsys, monkeypatch):
    monkeypatch.setattr(cli, "request", lambda *a: {"id": 8, "content": "SENSITIVE"})
    run(capsys, "take-archive --archive-id 7 --confirm", False)


@pytest.mark.parametrize("empty", [False, True])
def test_dashboard_matches_screen(capsys, monkeypatch, empty):
    states = [("unknown", "valid", "idle"), ("active", "unknown", "idle"),
              ("active", "valid", "failed"), ("disabled", "expired", "failed")]
    accounts = [dict(id=i, name="甲", status=s, cookie_status=c, sync_status=y, unread_count=i,
                     sync_error="SENSITIVE") for i, (s, c, y) in enumerate(states, 1)]
    calls = []

    def service(method, path, params=None):
        assert method == "GET"
        calls.append((path, params))
        if path == "/accounts":
            return {"items": [] if empty else accounts}
        if path == "/workbench/interaction-coverage":
            return {"totals": {"completion_pct": None if empty else 0}}
        assert path == "/workbench/publish-jobs" and params["limit"] == 100
        status = params.get("status", "published")
        return {"jobs": [] if empty else [
            {"job_id": n, "status": status, "content": "SENSITIVE"} for n in range(100, -1, -1)
        ]}

    monkeypatch.setattr(cli, "request", service)
    data = run(capsys, "dashboard")["data"]
    assert len(calls) == 4 and ("/workbench/publish-jobs", {"limit": 100, "status": "pending"}) in calls
    acc, jobs = data["accounts"], data["jobs"]
    if empty:
        assert acc["sync_failed"] is None and data["coverage"]["completion_pct"] is None
        assert jobs["by_status"]["published"] is None and not data["pending"]["truncated"]
    else:
        fields = ("total", "healthy", "attention", "unchecked", "sync_failed", "unread_count")
        assert [acc[k] for k in fields] == [4, 1, 2, 1, 2, 10]
        assert [row["id"] for row in acc["items"]] == [3, 4, 2, 1]
        assert jobs["by_status"]["published"] == 100 and jobs["by_status"]["failed"] == 0
        assert [j["job_id"] for j in jobs["recent"]] == [100, 99, 98, 97, 96]
        assert data["pending"] == {"count": 100, "limit": 100, "truncated": True}
        assert data["coverage"]["completion_pct"] == 0


@pytest.mark.parametrize("status", [200, 302, 403, 504, "timeout", "invalid", "unconfirmed"])
def test_cancel_transport(capsys, monkeypatch, status):
    calls = []
    monkeypatch.setenv("NBDPSY_XHS_API_BASE", "https://other.invalid")
    monkeypatch.setattr(cli, "get_secret", lambda key: "SENSITIVE" if key == "NBDPSY_XHS_API_KEY" else None)

    def opened(opener, req, **kw):
        calls.append((req.full_url, req.get_header("User-agent")))
        assert req.get_method() == "POST" and req.get_header("Authorization") == "Bearer SENSITIVE"
        assert json.loads(req.data) == {"account_id": 7, "confirmed": True}
        redirect = next(h for h in opener.handlers if isinstance(h, request.HTTPRedirectHandler))
        assert redirect.redirect_request(req, None, 302, "", {}, "https://other.invalid") is None
        if status == "invalid":
            return BytesIO(b"SENSITIVE")
        if status == "timeout":
            raise TimeoutError("SENSITIVE")
        if status == "unconfirmed":
            return BytesIO(b'{"ok":false,"status":"publishing"}')
        if status != 200:
            raise HTTPError(req.full_url, status, "SENSITIVE", {}, BytesIO(b"SENSITIVE"))
        return BytesIO(b'{"ok":true,"status":"canceled"}')

    monkeypatch.setattr(request.OpenerDirector, "open", opened)
    result = run(capsys, "cancel --account-id 7 --job-id 5 --confirm", status == 200)
    assert calls == [("https://xhs.nbdpsy.com/api/messages/workbench/publish-jobs/5/cancel", "NBDpsy-Shuyingjia-CLI")]
    if status == "unconfirmed":
        assert result["data"]["status"] == "publishing"
