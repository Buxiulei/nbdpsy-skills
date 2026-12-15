"""薯营家图文、视频、私信与欢迎语。命令行只接收文案文件名，未确认时只做本地校验。"""
import base64
import re
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote
from uuid import UUID

_VIDEO_EXTENSIONS = {".mp4", ".mov", ".flv", ".f4v", ".mkv", ".rm", ".rmvb", ".m4v", ".mpg", ".mpeg", ".ts"}


def register_actions(add):
    p = add("publish", "单号发布图文或视频，图片按参数顺序上传", _publish, change=True)
    p.add_argument("--account-id", type="positive", required=True)
    p.add_argument("--title-file", required=True, help="标题 UTF-8 文件，- 表示标准输入")
    p.add_argument("--text-file", required=True, help="正文 UTF-8 文件，- 表示标准输入")
    media = p.add_mutually_exclusive_group(required=True)
    media.add_argument("--image", action="append", help="本地 JPEG、PNG 或 WebP，可重复")
    media.add_argument("--video", help="单个本地视频，最大 4 GiB，支持 " + " ".join(sorted(_VIDEO_EXTENSIONS)))
    p.add_argument("--cover", help="视频封面，可选本地 JPEG、PNG 或 WebP，最大 10 MiB")
    p.add_argument("--topic", action="append", default=[], help="单个话题，可重复")
    p.add_argument("--mention", action="append", default=[], help="单个昵称，可重复，默认不提及")
    p.add_argument("--schedule-time", help="未来的 ISO 8601 时间，含时区偏移")

    p = add("threads", "私信会话列表", _threads)
    p.add_argument("--account-id", type="positive")
    p.add_argument("--unread-only", action="store_true")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--limit", type="positive", default=50)
    p = add("messages", "读取会话消息及已读快照", _messages)
    p.add_argument("--thread-id", type="positive", required=True)
    p.add_argument("--before-id", type="positive")
    p.add_argument("--limit", type="positive", default=50)
    for command, label, path in (("pinned", "可发送的置顶笔记", "pinned-notes"),
                                 ("poster", "本会话发件账号的预约海报", "poster")):
        p = add(command, label, lambda a, req, path=path: req("GET", f"/threads/{a.thread_id}/{path}"))
        p.add_argument("--thread-id", type="positive", required=True)

    for command, label in (("reply", "回复私信"), ("send-note", "发送笔记卡片或链接"),
                           ("mark-read", "标记会话已读至指定位置")):
        p = add(command, label, _mark_read if command == "mark-read" else _send, change=True)
        p.add_argument("--account-id", type="positive", required=True)
        p.add_argument("--thread-id", type="positive", required=True)
        if command == "mark-read":
            p.add_argument("--message-id", type="positive", required=True)
            p.add_argument("--snapshot-id", type="positive", required=True)
        else:
            p.add_argument("--client-id", type=UUID, required=True, help="每条新消息一个 UUID，同一次发送固定不变")
            p.add_argument("--text-file" if command == "reply" else "--url-file",
                           required=True, help="UTF-8 文件，- 表示标准输入")
            if command == "send-note":
                p.add_argument("--format", choices=("card", "link"), required=True)

    p = add("sync", "同步私信，明确指定一个账号或全部账号", _sync, change=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--account-id", type="positive")
    group.add_argument("--all", action="store_true")
    add("welcome", "查看欢迎语、启用账号和海报", lambda a, req: req("GET", "/welcome"))
    p = add("set-welcome", "管理员替换欢迎语和完整启用名单，未列入的账号将停用", _set_welcome, change=True)
    p.add_argument("--text-file", required=True, help="UTF-8 文件，- 表示标准输入")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--enabled-account-id", action="append", type="positive", help="保留启用的账号，可重复")
    group.add_argument("--disable-all", action="store_true", help="全部停用")


def _text(path, limit=1000):
    if path == "-":
        raw = sys.stdin.read(4097)
    else:
        if not Path(path).is_file():
            raise ValueError
        with open(path, encoding="utf-8-sig") as src:
            raw = src.read(4097)
    value = raw.strip()
    if len(raw) > 4096 or not 1 <= len(value) <= limit:
        raise ValueError
    return value


# 与工作台标题显示长度对齐，表情序列额外计一字。
_EMOJI = re.compile(
    r"[\U0001F1E6-\U0001F1FF]{2}|"
    r"[\U0001F300-\U0001F9FF\U0001FA70-\U0001FAFF\u2600-\u27BF][\U0001F3FB-\U0001F3FF\uFE0F\u200D]*"
    r"(?:[\U0001F300-\U0001F9FF\U0001FA70-\U0001FAFF\u2600-\u27BF][\U0001F3FB-\U0001F3FF\uFE0F]*)*"
)


def _tags(values):
    tags = list(dict.fromkeys(v.strip().lstrip("#@＃＠").strip() for v in values))
    if len(tags) > 10 or any(not 1 <= len(v) <= 32 or re.search(r"[,，、\n]", v) for v in tags):
        raise ValueError
    return tags


def _images(paths, encode):
    from PIL import Image
    if not 1 <= len(paths) <= 18:
        raise ValueError
    total, images = 0, []
    for path in map(Path, paths):
        if not path.is_file():
            raise ValueError
        with path.open("rb") as src:
            data = src.read(10 * 1024 * 1024 + 1)
        total += len(data)
        if len(data) > 10 * 1024 * 1024 or total > 32 * 1024 * 1024:
            raise ValueError
        try:
            with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
                mime = image.format.lower()
                image.verify()
        except (OSError, SyntaxError, Image.DecompressionBombError):
            raise ValueError from None
        if encode:
            images.append(f"data:image/{mime};base64," + base64.b64encode(data).decode("ascii"))
    return images


def _upload_video(request, account_id, path, stat):
    route = "/workbench/video-uploads"
    size = stat.st_size
    with path.open("rb") as src:
        session = request("POST", route, json={"account_id": account_id, "filename": path.name, "total_size": size})
        upload_id = session.get("upload_id")
        chunk_size, count = session.get("chunk_size"), session.get("chunk_count")
        if (not isinstance(upload_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{22}", upload_id)
                or type(chunk_size) is not int or not 0 < chunk_size <= 90 * 1024 ** 2
                or type(count) is not int or count != (size + chunk_size - 1) // chunk_size):
            raise ValueError("upload_receipt")
        for index in range(count):
            expected = min(chunk_size, size - index * chunk_size)
            chunk = src.read(expected)
            if len(chunk) != expected:
                raise ValueError("video_changed")
            receipt = request("POST", f"{route}/{upload_id}/chunks/{index}",
                              params={"account_id": account_id}, data=chunk)
            fields = {"index": index, "size": expected, "chunk_count": count}
            if any(type(receipt.get(k)) is not int or receipt[k] != v for k, v in fields.items()):
                raise ValueError("upload_receipt")
        current = path.stat()
        if current.st_size != size or current.st_mtime_ns != stat.st_mtime_ns:
            raise ValueError("video_changed")
    return upload_id


def _publish(a, request):
    if a.title_file == a.text_file == "-":
        raise ValueError
    title, content = _text(a.title_file, 20), _text(a.text_file, 900)
    if re.search(r"#[^#\s]+$", content):
        raise ValueError("embedded_topics")
    topics, mentions = _tags(a.topic), _tags(a.mention)
    if (len(title) + len(_EMOJI.findall(title)) > 20 or
            len(content) + sum(len(t) + 2 for t in topics + mentions) > 1000):
        raise ValueError
    if a.schedule_time is not None:
        when = datetime.fromisoformat(a.schedule_time)
        if when.tzinfo is None or when <= datetime.now(timezone.utc):
            raise ValueError
    if a.video is not None:
        path = Path(a.video)
        if path.suffix.lower() not in _VIDEO_EXTENSIONS or not path.is_file():
            raise ValueError("video")
        stat = path.stat()
        if not 0 < stat.st_size <= 4 * 1024 ** 3:
            raise ValueError("video")
        preview = {"media_type": "video", "video_size": stat.st_size, "has_cover": a.cover is not None}
        media = {"video_size": stat.st_size}
        if a.cover is not None:
            if Path(a.cover).suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                raise ValueError("cover")
            try:
                covers = _images([a.cover], a.confirm)
            except ValueError:
                raise ValueError("cover") from None
            if a.confirm:
                media["cover"] = covers[0]
        if a.confirm:
            media["video_upload_id"] = _upload_video(request, a.account_id, path, stat)
            if a.schedule_time is not None and when <= datetime.now(timezone.utc):
                raise ValueError("schedule_expired")
    else:
        if a.cover is not None:
            raise ValueError("cover")
        preview = {"image_count": len(a.image)}
        media = {"images": _images(a.image, a.confirm)}
    if not a.confirm:
        return {"account_id": a.account_id, **preview, "schedule_time": a.schedule_time,
                "title_length": len(title) + len(_EMOJI.findall(title)), "text_length": len(content),
                "topic_count": len(topics), "mention_count": len(mentions)}
    job = request("POST", "/workbench/publish-jobs", json={
        "account_id": a.account_id, "confirmed": True, "title": title, "content": content,
        **media, "topics": topics, "mentions": mentions, "schedule_time": a.schedule_time,
    })
    if type(job.get("job_id")) is not int or job["job_id"] <= 0:
        return {"ok": False, "status": "unknown", "account_id": a.account_id}
    owner = job.get("account_id", a.account_id)
    if type(owner) is not int or owner != a.account_id or job.get("status") != "pending":
        return {"ok": False, "status": "unknown", "account_id": a.account_id, "job_id": job["job_id"]}
    return {"job_id": job["job_id"], "status": "pending", "account_id": a.account_id}


def _threads(a, request):
    if a.limit > 100 or a.offset < 0:
        raise ValueError
    params = {"offset": a.offset, "limit": a.limit, "unread_only": a.unread_only}
    if a.account_id is not None:
        params["account_id"] = a.account_id
    return request("GET", "/threads", params=params)


def _messages(a, request):
    if a.limit > 100:
        raise ValueError
    params = {"limit": a.limit}
    if a.before_id is not None:
        params["before_id"] = a.before_id
    return request("GET", f"/threads/{a.thread_id}/messages", params=params)


def _check_thread(a, request):
    """私信写接口只收 thread_id，先在指定账号的会话中核对，不接受其他账号的线程。"""
    offset = 0
    while True:
        page = request("GET", "/threads", params={"account_id": a.account_id, "limit": 100, "offset": offset})
        if type(page.get("total")) is not int or not isinstance(page.get("items"), list):
            raise ValueError("invalid_response")
        for row in page["items"]:
            if (isinstance(row, dict) and type(row.get("id")) is int and row["id"] == a.thread_id and
                    type(row.get("account_id")) is int and row["account_id"] == a.account_id):
                return
        offset += len(page["items"])
        if not page["items"] or offset >= page["total"]:
            raise ValueError


def _note_url(path):
    url = _text(path)
    base, sep, query = url.partition("?")
    if not re.fullmatch(r"https://(?:www\.xiaohongshu\.com/(?:explore|discovery/item)/[0-9a-fA-F]{24}"
                        r"|xhslink\.com/(?:[ao]/)?(?!(?i:redirect)$)[a-zA-Z0-9_-]{5,64})", base):
        raise ValueError
    for param in query.split("&") if sep else []:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+=(?:[A-Za-z0-9._~!+*/=,-]|%[0-9a-fA-F]{2})*", param):
            raise ValueError
        key, value = param.split("=", 1)
        decoded = unquote(value, errors="strict")
        if (key.lower() in {"redirect", "redirect_uri", "redirect_url", "url", "next", "returnurl"}
                or not decoded.isprintable() or decoded.startswith("//") or "://" in decoded or "\\" in decoded):
            raise ValueError
    return url


def _send(a, request):
    target = {"account_id": a.account_id, "thread_id": a.thread_id, "client_id": str(a.client_id)}
    if hasattr(a, "url_file"):
        path, value = "note", _note_url(a.url_file)
        body = {"format": a.format, "url": value}
    else:
        path, value = "reply", _text(a.text_file)
        body = {"text": value}
    if not a.confirm:
        return {**target, "format": body.get("format", "text"), "length": len(value)}
    _check_thread(a, request)
    body["client_id"] = target["client_id"]
    receipt = request("POST", f"/threads/{a.thread_id}/{path}", json=body)
    card = body.get("format") == "card"
    matched = (type(receipt.get("thread_id")) is int and receipt["thread_id"] == a.thread_id
               and receipt.get("client_id") == target["client_id"] and receipt.get("direction") == "outbound"
               and receipt.get("kind") == ("card" if card else "text")
               and receipt.get("note_url" if card else "content") == value)
    status = receipt.get("status")
    if not matched or status not in ("sent", "failed", "sending"):
        status = "unknown"
    return {**target, "status": status, "delivery_confirmed": status == "sent"}


def _mark_read(a, request):
    if a.snapshot_id < a.message_id:
        raise ValueError
    body = {"message_id": a.message_id, "snapshot_id": a.snapshot_id}
    if not a.confirm:
        return {"account_id": a.account_id, "thread_id": a.thread_id, **body}
    _check_thread(a, request)
    result = request("POST", f"/threads/{a.thread_id}/read", json=body)
    if type(result.get("unread_count")) is not int or result["unread_count"] < 0:
        raise ValueError("invalid_response")
    return {"unread_count": result["unread_count"]}


def _sync(a, request):
    if not a.confirm:
        return {"all": a.all, "account_id": a.account_id}
    result = request("POST", "/sync", json={} if a.all else {"account_id": a.account_id})
    queued, skipped = result.get("queued"), result.get("skipped")
    if not isinstance(queued, list) or not isinstance(skipped, list):
        raise ValueError("invalid_response")
    return {"queued": queued, "skipped": skipped, "ok": bool(queued) and not skipped}


def _set_welcome(a, request):
    text = _text(a.text_file)
    ids = [] if a.disable_all else sorted(set(a.enabled_account_id))
    if not a.confirm:
        return {"replace_all": True, "enabled_account_ids": ids, "text_length": len(text)}
    receipt = request("POST", "/welcome", json={"text": text, "enabled_account_ids": ids})
    if not isinstance(receipt.get("accounts"), list) or not all(
        isinstance(row, dict) and type(row.get("account_id")) is int and type(row.get("enabled")) is bool
        for row in receipt["accounts"]
    ):
        raise ValueError("invalid_response")
    enabled = sorted(row["account_id"] for row in receipt["accounts"] if row["enabled"] is True)
    return {"ok": receipt.get("text") == text and enabled == ids, "enabled_account_ids": enabled}
