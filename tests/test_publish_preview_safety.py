"""发布 CLI 预演不能分派其他操作，参数错误必须早于凭据读取和任何写入。"""
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "nbdpsy-xiaohongshu-creator" / "scripts"))
import publish_note as pn
import publish_video as pv


@pytest.mark.parametrize("cli, options", [
    *[(pn, args) for args in (
        "--list-accounts", "--self-check", "--extension-info", "--wait-login --since t",
        "--check-cookie account", "--notes account", "--notes account --refresh", "--refresh",
        "--delete-note --account account --title title", "--delete-status id",
        "--list-jobs", "--reschedule 0 --schedule now", "--reschedule 42 --schedule now",
        "--cancel 0", "--cancel 42", "--upload-images cover.jpg", "--list-uploads",
        "--manifest", "--artifacts 0 --out images", "--job 0 --ledger ledger.md",
    )],
    *[(pv, args) for args in (
        "--job 0", "--recheck 0", "--fix-cover --job 42 --cover cover.jpg",
        "--record-remedy id --job 42 --ledger ledger.md",
    )],
    (pn, "--confirm-cover cover.jpg --confirmed-by reviewer"),
    (pv, "--confirm-cover cover.jpg --confirmed-by reviewer"),
])
def test_preview_rejects_other_operations(cli, options, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [cli.__name__, *options.split(), "--dry-run"])
    secret = Mock(return_value=None)
    confirm = Mock(return_value={})
    monkeypatch.setattr(cli.nbdpsy_common, "get_secret", secret)
    monkeypatch.setattr(cli, "confirm_cover_receipt", confirm)
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2
    error = capsys.readouterr().err.splitlines()[-1]
    assert "--dry-run" in error and options.split()[0] in error
    secret.assert_not_called()
    confirm.assert_not_called()


@pytest.mark.parametrize("cli", [pn, pv])
@pytest.mark.parametrize("value", ["", " \t "])
@pytest.mark.parametrize("extra", [[], ["--dry-run"]])
def test_explicit_blank_schedule_is_rejected(cli, value, extra, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [cli.__name__, "--schedule", value, *extra])
    secret = Mock(return_value=None)
    monkeypatch.setattr(cli.nbdpsy_common, "get_secret", secret)
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2
    assert "--schedule" in capsys.readouterr().err.splitlines()[-1]
    secret.assert_not_called()


@pytest.mark.parametrize("media", ["--video", "--audio"])
@pytest.mark.parametrize("schedule", [None, "2030-01-01T09:30:00+08:00"])
def test_video_preview_echoes_account_and_schedule(media, schedule, tmp_path, monkeypatch, capsys):
    note = tmp_path / "post.md"
    note.write_text("---\ntitle: 标题\n---\n## 发布文案\n正文\n", encoding="utf-8")
    argv = ["publish_video", "--dry-run", "--note", str(note), "--account", "测试号",
            media, "media", "--cover", "cover.jpg", "--api-base", "https://api.test"]
    if schedule is not None:
        argv.extend(["--schedule", schedule])
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(pv.nbdpsy_common, "get_secret", Mock(return_value="test"))
    monkeypatch.setattr(pv, "check_cover_receipt", Mock(return_value={"ok": True}))
    monkeypatch.setattr(pn, "send_request", Mock(side_effect=AssertionError("unexpected request")))
    with pytest.raises(SystemExit) as exc:
        pv.main()
    assert exc.value.code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["outcome"] == "dry_run" and out["account"] == "测试号"
    assert out["schedule_time"] == schedule
    assert not (tmp_path / pn.LEDGER_NAME).exists()
    pn.send_request.assert_not_called()


def test_reschedule_now_still_dispatches(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["publish_note", "--reschedule", "42", "--schedule", "now",
                                      "--api-base", "https://api.test"])
    monkeypatch.setattr(pn.nbdpsy_common, "get_secret", Mock(return_value="test"))
    reschedule = Mock(return_value={"ok": True})
    monkeypatch.setattr(pn, "reschedule_job", reschedule)
    pn.main()
    reschedule.assert_called_once_with("https://api.test", "test", 42, "now")


@pytest.mark.parametrize("cli", [pn, pv])
def test_preview_keeps_local_checks(cli, tmp_path, monkeypatch):
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] done\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [cli.__name__, "--dry-run", "--ledger-check", str(ledger)])
    secret = Mock(return_value=None)
    monkeypatch.setattr(cli.nbdpsy_common, "get_secret", secret)
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
    secret.assert_not_called()
