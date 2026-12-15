"""薯营家命令行写入保护。只使用临时文件、内存模拟服务，不读取运营凭据。"""
import base64
import io
import json
import sys
from pathlib import Path
from unittest.mock import Mock, call

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parents[1] / "nbdpsy-xiaohongshu-creator" / "scripts"))
import shuyingjia

CLIENT = "7827fc38-fd7e-4a9e-a595-7bfb16ac3cc9"
THREAD = ["--account-id", "7", "--thread-id", "13"]
SEND = THREAD + ["--client-id", CLIENT]
BODY = "私密正文仅限本地预览"
URL = "https://www.xiaohongshu.com/explore/" + "b" * 24 + "?source=private"
PAGE = {"total": 1, "items": [{"id": 13, "account_id": 7}]}
TEXT = ["--text-file", "body.txt"]
PUBLISH = ["publish", "--account-id", "7", "--title-file", "title.txt",
           *TEXT, "--image", "cover.png", "--image", "inner.jpg"]


@pytest.fixture
def cli(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    Path("body.txt").write_text(BODY + "\n", encoding="utf-8")
    Path("title.txt").write_text("标题🌿", encoding="utf-8")
    Path("note.txt").write_text(URL, encoding="utf-8")
    Image.new("RGB", (2, 2), "red").save("cover.png")
    Image.new("RGB", (2, 2), "blue").save("inner.jpg")
    service = Mock()
    monkeypatch.setattr(shuyingjia, "request", service)
    monkeypatch.setattr(shuyingjia, "get_secret", lambda *a, **kw: pytest.fail("不应读取凭据"))

    def run(argv, success=True):
        code = shuyingjia.main(argv)
        output = capsys.readouterr()
        result = json.loads(output.out)
        assert (code == 0) is success and result["ok"] is success
        for private in (URL, BODY, "标题🌿", "base64,", "private-debug"):
            assert private not in str(result) + output.err
        return result
    return run, service


@pytest.mark.parametrize("argv", [
    PUBLISH, ["reply", *SEND, *TEXT], ["send-note", *SEND, "--url-file", "note.txt", "--format", "card"],
    ["mark-read", *THREAD, "--message-id", "15", "--snapshot-id", "18"], ["sync", "--all"],
    ["set-welcome", *TEXT, "--enabled-account-id", "7"], ["set-welcome", *TEXT, "--disable-all"],
])
def test_dry_run_never_requests(cli, argv):
    run, service = cli
    assert run(argv)["dry_run"] is True
    service.assert_not_called()


@pytest.mark.parametrize("argv", [
    ["sync"], ["sync", "--all", "--account-id", "2"], ["sync", "--account-id", "0"],
    ["set-welcome", *TEXT], ["set-welcome", *TEXT, "--disable-all", "--enabled-account-id", "7"],
    ["reply", *THREAD, *TEXT], ["reply", *THREAD, "--client-id", "other", *TEXT],
    ["reply", *SEND, *TEXT, "--thread-id", "12"],
    ["send-note", *SEND, "--url-file", "note.txt"], ["send-note", *SEND, "--format", "card", "--url-file", "body.txt"],
    ["mark-read", *THREAD, "--message-id", "17", "--snapshot-id", "14"],
    PUBLISH + ["--account-id", "5"], PUBLISH + ["--schedule-time", "2030-01-01T00:00:00"],
    PUBLISH + ["--schedule-time", "2000-01-01T12:00:00Z"], PUBLISH + ["--image", "body.txt"],
    PUBLISH + ["--image", "https://example.invalid/p.png"], PUBLISH + ["--image", "cover.png"] * 17,
    PUBLISH + ["--mention", "字" * 33], PUBLISH + ["--topic", "#"],
    ["publish", "--account-id", "7", "--title-file", "-", "--text-file", "-", "--image", "cover.png"],
])
def test_incomplete_or_ambiguous_inputs_block_even_with_confirm(cli, argv):
    run, service = cli
    run([*argv, "--confirm"], False)
    service.assert_not_called()


def test_publish_order_and_redacted_receipt(cli, monkeypatch):
    run, service = cli
    service.return_value = {"job_id": 3, "status": "pending", "debug": "private-debug"}
    when = "2099-02-01T12:30:00+08:00"
    args = [*PUBLISH, "--topic", "#春天", "--topic", "春天", "--mention", "@作者", "--schedule-time", when]
    assert run(args + ["--confirm"])["data"] == {"account_id": 7, "job_id": 3, "status": "pending"}
    images = [f"data:image/{mime};base64," + base64.b64encode(Path(name).read_bytes()).decode()
              for mime, name in (("png", "cover.png"), ("jpeg", "inner.jpg"))]
    service.assert_called_once_with("POST", "/workbench/publish-jobs", json={
        "account_id": 7, "confirmed": True, "title": "标题🌿", "content": BODY, "images": images,
        "topics": ["春天"], "mentions": ["作者"], "schedule_time": when,
    })
    service.return_value = {"jobs": [{"job_id": 3}]}
    monkeypatch.setattr(sys, "stdin", io.StringIO(BODY))
    assert run([*("-" if x == "body.txt" else x for x in PUBLISH), "--confirm"], False)["data"]["status"] == "unknown"
    assert service.call_args.kwargs["json"]["mentions"] == []
    assert service.call_count == 2


@pytest.mark.parametrize("title,body", [("题" * 19 + "😀", BODY), ("题", "字" * 901), ("题", BODY + "\n#话题\n")])
def test_publish_text_guard_also_runs_offline(cli, title, body):
    run, service = cli
    Path("title.txt").write_text(title, encoding="utf-8")
    Path("body.txt").write_text(body, encoding="utf-8")
    for args in (PUBLISH, PUBLISH + ["--confirm"]):
        run(args, False)
    service.assert_not_called()


@pytest.mark.parametrize("argv,path,params", [
    (["threads", "--account-id", "7", "--unread-only", "--offset", "5"], "/threads",
     {"account_id": 7, "unread_only": True, "limit": 50, "offset": 5}),
    (["messages", "--thread-id", "13", "--before-id", "20", "--limit", "8"],
     "/threads/13/messages", {"before_id": 20, "limit": 8}),
    (["pinned", "--thread-id", "13"], "/threads/13/pinned-notes", None),
    (["poster", "--thread-id", "13"], "/threads/13/poster", None),
    (["welcome"], "/welcome", None),
])
def test_read_paths(cli, argv, path, params):
    run, service = cli
    service.return_value = {"items": []}
    assert run(argv)["data"] == {"items": []}
    service.assert_called_once_with("GET", path, **({"params": params} if params else {}))


def test_wrong_account_never_writes(cli):
    run, service = cli
    service.return_value = {"items": [{"id": 13, "account_id": 6}], "total": 1}
    for args in (["reply", *SEND, *TEXT], ["send-note", *SEND, "--format", "link", "--url-file", "note.txt"],
                 ["mark-read", *THREAD, "--message-id", "3", "--snapshot-id", "4"]):
        run(args + ["--confirm"], False)
    assert service.call_args_list == [call("GET", "/threads", params={"account_id": 7, "limit": 100, "offset": 0})] * 3


@pytest.mark.parametrize("fmt", ["text", "link", "card"])
def test_message_verifies_account_and_receipt(cli, fmt):
    run, service = cli
    first = {"items": [{"account_id": 7, "id": 1}], "total": 2}
    receipt = {"thread_id": 13, "client_id": CLIENT, "direction": "outbound", "status": "sent",
               "kind": "card" if fmt == "card" else "text", "content": BODY if fmt == "text" else URL,
               "note_url": URL if fmt == "card" else None, "debug": "private-debug"}
    service.side_effect = [first, PAGE, receipt]
    if fmt == "text":
        args, path, body = ["reply", *TEXT], "reply", {"text": BODY}
    else:
        args, path, body = ["send-note", "--format", fmt, "--url-file", "note.txt"], "note", {"url": URL, "format": fmt}
    assert run([*args, *SEND, "--confirm"])["data"]["delivery_confirmed"] is True
    assert service.call_args_list[1].kwargs["params"]["offset"] == 1
    service.assert_called_with("POST", "/threads/13/" + path, json={"client_id": CLIENT, **body})


@pytest.mark.parametrize("change", [{"status": "sending"}, {"status": "failed"}, {"status": "unknown"},
                                     {"thread_id": 15}, {"content": "other"}, {"client_id": "other"}])
def test_uncertain_delivery_never_retries(cli, change):
    run, service = cli
    service.side_effect = [PAGE, {"thread_id": 13, "client_id": CLIENT, "direction": "outbound", "status": "sent",
                                 "kind": "text", "content": BODY, "error": "private-debug", **change}]
    assert run(["reply", *SEND, *TEXT, "--confirm"], False)["data"]["delivery_confirmed"] is False
    assert service.call_count == 2


def test_snapshot_sync_and_welcome_scope(cli):
    run, service = cli
    service.side_effect = [PAGE, {"unread_count": 1}, {"queued": [7], "skipped": []},
                           {"queued": [7, 8], "skipped": []},
                           {"text": BODY, "accounts": [{"account_id": 7, "enabled": True}]},
                           {"text": BODY, "accounts": [{"account_id": 7, "enabled": False}]}]
    run(["mark-read", *THREAD, "--message-id", "5", "--snapshot-id", "9", "--confirm"])
    service.assert_called_with("POST", "/threads/13/read", json={"message_id": 5, "snapshot_id": 9})
    run(["sync", "--account-id", "7", "--confirm"])
    service.assert_called_with("POST", "/sync", json={"account_id": 7})
    run(["sync", "--all", "--confirm"])
    service.assert_called_with("POST", "/sync", json={})
    run(["set-welcome", *TEXT, "--enabled-account-id", "7", "--confirm"])
    service.assert_called_with("POST", "/welcome", json={"text": BODY, "enabled_account_ids": [7]})
    run(["set-welcome", *TEXT, "--disable-all", "--confirm"])
    service.assert_called_with("POST", "/welcome", json={"text": BODY, "enabled_account_ids": []})
