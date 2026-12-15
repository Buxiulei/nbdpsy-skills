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


VIDEO = ["publish", "--account-id", "7", "--title-file", "title.txt", *TEXT, "--video", "clip.MP4"]
UPLOAD = {"upload_id": "Aa_" + "7" * 18 + "-", "chunk_size": 4, "chunk_count": 2}
CHUNK = {"index": 0, "size": 4, "chunk_count": 2}


@pytest.mark.parametrize("owner,ok", [(7, True), (8, False), (7.0, False), ("7", False), (None, False)])
def test_publish_receipt_must_match_confirmed_account(cli, owner, ok):
    run, service = cli
    Path("clip.MP4").write_bytes(b"abcdefg")
    service.side_effect = [UPLOAD, CHUNK, {**CHUNK, "index": 1, "size": 3},
                           {"account_id": owner, "job_id": 6, "status": "pending", "debug": "private-debug"}]
    data = run([*VIDEO, "--confirm"], ok)["data"]
    if ok:
        assert data == {"account_id": 7, "job_id": 6, "status": "pending"}
    else:
        assert data == {"ok": False, "account_id": 7, "job_id": 6, "status": "unknown"}
    assert service.call_count == 4


@pytest.mark.parametrize("ext", ["MP4", "mov", "flv", "f4v", "mkv", "rm", "rmvb", "m4v", "mpg", "mpeg", "ts"])
def test_video_preview_only_reads_local_metadata(cli, ext):
    run, service = cli
    name = "clip." + ext
    with open(name, "wb") as out:
        out.truncate(4 * 1024 ** 3)
    result = run([*VIDEO[:-1], name])
    assert result["dry_run"] and name not in str(result)
    data = result["data"]
    assert data["media_type"] == "video" and data["video_size"] == 4 * 1024 ** 3
    assert data["has_cover"] is False
    assert run([*VIDEO[:-1], name, "--cover", "cover.png"])["data"]["has_cover"] is True
    service.assert_not_called()


@pytest.mark.parametrize("argv", [
    VIDEO[:-2], VIDEO + ["--image", "cover.png"], PUBLISH + ["--cover", "cover.png"],
    VIDEO + ["--video", "clip.MP4"], VIDEO + ["--cover", "cover.png", "--cover", "inner.jpg"],
    VIDEO[:-1] + ["missing.mp4"], VIDEO[:-1] + ["empty.mov"], VIDEO[:-1] + ["large.mp4"],
    VIDEO[:-1] + ["body.txt"], VIDEO + ["--cover", "fake.jpg"], VIDEO + ["--cover", "large.png"],
    VIDEO + ["--schedule-time", "2000-01-01T00:00:00Z"], VIDEO + ["--topic", "#"],
])
def test_video_validation_precedes_upload(cli, argv):
    run, service = cli
    Path("clip.MP4").write_bytes(b"abcdefg")
    Path("empty.mov").touch()
    Path("fake.jpg").write_bytes(b"invalid image")
    with open("large.mp4", "wb") as out:
        out.truncate(4 * 1024 ** 3 + 1)
    with open("large.png", "wb") as out:
        out.write(Path("cover.png").read_bytes())
        out.truncate(10 * 1024 ** 2 + 1)
    run(argv, False)
    run([*argv, "--confirm"], False)
    service.assert_not_called()


@pytest.mark.parametrize("cover", [True, False])
def test_video_publish_streams_and_checks_each_part(cli, cover):
    run, service = cli
    Path("clip.MP4").write_bytes(b"abcdefg")
    when = "2099-02-01T12:30:00+08:00"
    args = [*VIDEO, "--schedule-time", when, "--topic", "#新片", "--mention", "@作者", "--confirm"]
    payload = {"title": "标题🌿", "content": BODY, "topics": ["新片"], "mentions": ["作者"],
               "schedule_time": when, "account_id": 7, "confirmed": True,
               "video_upload_id": UPLOAD["upload_id"], "video_size": 7}
    if cover:
        args.extend(["--cover", "cover.png"])
        payload["cover"] = "data:image/png;base64," + base64.b64encode(Path("cover.png").read_bytes()).decode()
    service.side_effect = [UPLOAD, CHUNK, {**CHUNK, "index": 1, "size": 3},
                           {"job_id": 6, "status": "pending", "debug": "private-debug"}]
    assert run(args)["data"] == {"account_id": 7, "job_id": 6, "status": "pending"}
    route = "/workbench/video-uploads"
    chunks = route + "/" + UPLOAD["upload_id"] + "/chunks/"
    assert service.call_args_list == [
        call("POST", route, json={"account_id": 7, "filename": "clip.MP4", "total_size": 7}),
        call("POST", chunks + "0", params={"account_id": 7}, data=b"abcd"),
        call("POST", chunks + "1", params={"account_id": 7}, data=b"efg"),
        call("POST", "/workbench/publish-jobs", json=payload),
    ]


@pytest.mark.parametrize("receipts", [
    [{**UPLOAD, "upload_id": "invalid"}], [{**UPLOAD, "upload_id": "../" + "a" * 19}],
    [{**UPLOAD, "chunk_count": 1}], [{**UPLOAD, "chunk_size": 0}], [{**UPLOAD, "chunk_size": 4.0}],
    [UPLOAD, {**CHUNK, "index": False}], [UPLOAD, {**CHUNK, "index": 1}],
    [UPLOAD, {**CHUNK, "size": 3}], [UPLOAD, {**CHUNK, "chunk_count": 3}], [UPLOAD, TimeoutError()],
    [UPLOAD, CHUNK, {**CHUNK, "index": 1, "size": 3}, TimeoutError()],
])
def test_video_bad_receipts_never_retry_or_proceed(cli, receipts):
    run, service = cli
    Path("clip.MP4").write_bytes(b"abcdefg")
    service.side_effect = receipts
    run([*VIDEO, "--confirm"], False)
    assert service.call_count == len(receipts)
    assert sum(c.args[1].endswith("/publish-jobs") for c in service.call_args_list) == int(len(receipts) == 4)


@pytest.mark.parametrize("change", ["shorter", "longer", "expired"])
def test_video_changed_or_schedule_elapsed_during_upload(cli, monkeypatch, change):
    from datetime import datetime

    run, service = cli
    clip = Path("clip.MP4")
    clip.write_bytes(b"abcdefg")
    clock = Mock(wraps=datetime)
    clock.now.side_effect = [datetime.fromisoformat(f"2030-01-01T12:0{m}:00+08:00") for m in (0, 2)]
    monkeypatch.setattr("shuyingjia_actions.datetime", clock)

    def post(method, path, **kwargs):
        if path.endswith("/video-uploads"):
            if change == "shorter":
                clip.write_bytes(b"abc")
            return UPLOAD
        if path.endswith("/chunks/0"):
            return CHUNK
        if path.endswith("/chunks/1"):
            if change == "longer":
                clip.write_bytes(b"abcdefgh")
            return {**CHUNK, "index": 1, "size": 3}
        pytest.fail("不得提交发布")

    service.side_effect = post
    result = run([*VIDEO, "--schedule-time", "2030-01-01T12:01:00+08:00", "--confirm"], False)
    assert "未提交发布任务" in result["error"]
    assert service.call_count == (1 if change == "shorter" else 3)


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
