#!/usr/bin/env python3
"""薯营家工作台。默认只读，变更须显式 --confirm，标准输出为单个 JSON。"""
import argparse
import json as codec
import re
from urllib import request as http
from urllib.error import HTTPError
from urllib.parse import urlencode
from uuid import uuid4

from nbdpsy_common import XHS_API_KEY, get_secret
from shuyingjia_actions import register_actions


_BASE = "https://xhs.nbdpsy.com/api/messages"
_JOBS = "/workbench/publish-jobs"
_COVERAGE = "/workbench/interaction-coverage"
_ARCHIVES = "/workbench/content-archive"
_STATUSES = ("pending", "publishing", "published", "failed", "canceled")


class _NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(method, path, params=None, json=None, *, data=None):
    """固定 HTTPS 目标。禁代理、跳转和重试，绝不将密钥放入 URL。"""
    if data is not None:
        if (method != "POST" or json is not None or not isinstance(data, bytes)
                or not re.fullmatch(r"/workbench/video-uploads/[A-Za-z0-9_-]{22}/chunks/[0-9]+", path)):
            raise ValueError
    elif method not in ("GET", "POST") or not re.fullmatch(r"(?:/[a-z0-9-]+)+", path):
        raise ValueError
    key = get_secret(XHS_API_KEY)
    if not key or not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        raise ValueError("credentials")
    url = _BASE + path + ("?" + urlencode(params) if params else "")
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json",
               "User-Agent": "NBDpsy-Shuyingjia-CLI"}
    if method == "POST" and path == _JOBS:
        headers["Idempotency-Key"] = str(uuid4())
    body = data
    if data is not None:
        headers["Content-Type"] = "application/octet-stream"
    elif json is not None:
        headers["Content-Type"] = "application/json"
        body = codec.dumps(json, ensure_ascii=False).encode("utf-8")
    req = http.Request(url, body, headers, method=method)
    opener = http.build_opener(http.ProxyHandler({}), _NoRedirect())
    with opener.open(req, timeout=90) as response:
        data = codec.load(response)
    if not isinstance(data, dict):
        raise ValueError("invalid_response")
    if data.get("ok") is False:
        # 取消失败可能仍有可核对的当前任务状态。其余错误正文不交给调用方。
        if path.endswith("/cancel") and data.get("status") in _STATUSES:
            return {"ok": False, "status": data["status"]}
        raise ValueError("invalid_response")
    return data


def _state(account):
    if (account["status"] not in ("active", "unknown") or account["sync_status"] == "failed"
            or account["cookie_status"] not in ("valid", "unknown")):
        return "attention"
    return "healthy" if account["cookie_status"] == "valid" else "unchecked"


def _dashboard(args, req):
    accounts = req("GET", "/accounts")["items"]
    jobs = req("GET", _JOBS, params={"limit": 100})["jobs"][:100]
    pending = req("GET", _JOBS, params={"status": "pending", "limit": 100})["jobs"][:100]
    totals = req("GET", _COVERAGE)["totals"]
    # 与总览共用同一批任务统计和排序。账号与任务只选展示字段，不取私信内容。
    fields = ("id", "name", "status", "cookie_status", "sync_status", "last_synced_at", "unread_count")
    items = [{**{k: row.get(k) for k in fields}, "state": _state(row)} for row in accounts]
    order = ("attention", "unchecked", "healthy")
    items.sort(key=lambda row: order.index(row["state"]))
    counts = {s: sum(row["state"] == s for row in items) for s in order}
    job_fields = ("job_id", "account_id", "title", "media_type", "status", "created_at", "schedule_time")
    return {
        "accounts": {
            "total": len(items), **counts, "items": items,
            "unread_count": sum(row["unread_count"] or 0 for row in items),
            "sync_failed": sum(row["sync_status"] == "failed" for row in items) if items else None,
        },
        "jobs": {
            "sample_size": len(jobs), "limit": 100, "truncated": len(jobs) >= 100,
            "by_status": {s: sum(row["status"] == s for row in jobs) if jobs else None for s in _STATUSES},
            "recent": [{k: row.get(k) for k in job_fields} for row in jobs[:5]],
        },
        "pending": {"count": len(pending), "limit": 100, "truncated": len(pending) >= 100},
        "coverage": {k: totals.get(k) for k in ("public_notes", "combos_total", "combos_covered",
                                               "combos_pending", "completion_pct")},
    }


def _job(args, req):
    job = req("GET", f"{_JOBS}/{args.job_id}")
    owner = job.get("account_id")
    if (type(job.get("job_id")) is not int or job["job_id"] != args.job_id
            or type(owner) is not int or owner <= 0
            or (args.account_id is not None and owner != args.account_id)):
        raise ValueError("job_mismatch")
    return job


def _take_archive(args, req):
    if not args.confirm:
        return {"archive_id": args.archive_id, "updates_usage": True}
    archive = req("GET", f"{_ARCHIVES}/{args.archive_id}")
    if type(archive.get("id")) is not int or archive["id"] != args.archive_id:
        raise ValueError("invalid_response")
    return archive


def _cancel(args, req):
    target = {"account_id": args.account_id, "job_id": args.job_id}
    if not args.confirm:
        return target
    result = req("POST", f"{_JOBS}/{args.job_id}/cancel", json={"account_id": args.account_id, "confirmed": True})
    status = result.get("status")
    return {**target, "ok": result.get("ok") is True and status == "canceled",
            "status": status if status in _STATUSES else "unknown"}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse 的默认报错会回显原始参数，包括误传的密钥、私信或链接。
        raise ValueError("arguments")


class _Once(argparse.Action):
    """单值选项不能静默覆盖前一个账号、任务或消息。"""
    def __call__(self, parser, namespace, values, option_string=None):
        seen = vars(namespace).setdefault("_seen", set())
        if self.dest in seen:
            raise ValueError("arguments")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


def _positive(value):
    if not re.fullmatch("[1-9][0-9]*", value):
        raise ValueError
    return int(value)


def _parser():
    root = _Parser(prog="shuyingjia.py", description=__doc__, allow_abbrev=False)
    commands = root.add_subparsers(dest="command", required=True)
    catalog = []

    def add(name, description, handler, change=False):
        p = commands.add_parser(name, aliases=["manifest"] if name == "list" else [],
                                help=description, description=description, allow_abbrev=False)
        p.register("type", "positive", _positive)
        p.register("action", None, _Once)
        p.set_defaults(handler=handler, change=change)
        if change:
            p.add_argument("--confirm", action="count", default=0, help="执行操作，省略时仅本地预演")
        catalog.append((name, description, change, p))
        return p

    def manifest(args, req):
        return {"commands": [
            {"name": name, "description": desc, "requires_confirmation": change, "usage": p.format_usage().strip()}
            for name, desc, change, p in catalog
        ]}

    def read(name, description, path, *, limit=None, maximum=100, offset=False):
        def query(args, req):
            params = {k: v for k, v in vars(args).items()
                      if k in ("limit", "offset", "q", "status") and v is not None}
            if name == "jobs" and args.account_id is not None:
                params["account_id"] = args.account_id
            if params.get("limit", 0) > maximum or params.get("offset", 0) < 0 or len(params.get("q", "")) > 200:
                raise ValueError
            return req("GET", path.format(**vars(args)), params=params)

        p = add(name, description, query)
        if "{account_id}" in path or name == "jobs":
            p.add_argument("--account-id", type="positive", required=name != "jobs")
        if limit:
            p.add_argument("--limit", type="positive", default=limit, help=f"默认 {limit}，最多 {maximum}")
        if offset:
            p.add_argument("--offset", type=int, default=0)
        return p

    add("list", "列出命令、参数及确认要求", manifest)
    add("dashboard", "工作台总览，任务统计最近 100 条", _dashboard)
    read("me", "当前运营者及角色", "/workbench/me")
    read("accounts", "授权账号、登录与私信同步状态", "/accounts")
    read("jobs", "发布任务列表", _JOBS, limit=50).add_argument("--status", choices=_STATUSES)
    p = add("job", "核对单个任务状态，可同时核对所属账号", _job)
    p.add_argument("--job-id", type="positive", required=True)
    p.add_argument("--account-id", type="positive", help="指定时仅显示该账号的任务")
    read("notes", "账号笔记数据", "/workbench/accounts/{account_id}/notes")
    read("ledger", "账号发文台账", "/workbench/accounts/{account_id}/published-notes", limit=50, maximum=200, offset=True)
    read("interactions", "账号笔记互动明细", "/workbench/accounts/{account_id}/self-interactions")
    read("coverage", "互动覆盖率", _COVERAGE)
    read("archives", "搜索共享内容库", _ARCHIVES, limit=50, maximum=200).add_argument("--q")
    p = add("take-archive", "取用内容，会更新使用次数和时间", _take_archive, change=True)
    p.add_argument("--archive-id", type="positive", required=True)
    read("videos", "视频任务列表", "/workbench/video/jobs", limit=20, offset=True)
    p = add("cancel", "取消指定账号的待发布任务", _cancel, change=True)
    p.add_argument("--account-id", type="positive", required=True)
    p.add_argument("--job-id", type="positive", required=True)
    register_actions(add)
    return root


def _blocked(*args, **kwargs):
    raise ValueError("preview")


def main(argv=None):
    output = {"ok": False, "command": None}
    try:
        args = _parser().parse_args(argv)
        if args.change and args.confirm > 1:
            raise ValueError("arguments")
        dry_run = args.change and not args.confirm
        output.update(command=args.command, dry_run=dry_run)
        data = args.handler(args, _blocked if dry_run else request)
        ok = data.get("ok") is not False and data.get("delivery_confirmed") is not False
        if not ok:
            data = {k: v for k, v in data.items() if k not in ("error", "detail")}
            output["error"] = "操作未确认，请先核对回执和当前状态"
        output.update(ok=ok, data=data)
    except HTTPError as exc:
        exc.close()
        output.update(status=exc.code, error={
            401: "请检查运营 API Key", 403: "无权执行该操作", 404: "记录不存在或无权访问",
            409: "状态已变化，请先刷新核对", 422: "请求参数无效", 429: "请求过多，请稍后核对",
        }.get(exc.code, "工作台请求失败，请先核对当前状态"))
    except (ValueError, FileNotFoundError) as exc:
        output["error"] = {
            "credentials": "请先配置 NBDPSY_XHS_API_KEY",
            "arguments": "命令或参数无效，请查看 --help 或 list",
            "embedded_topics": "请移除正文末尾的话题，改用 --topic 逐个指定",
            "video": "请选择支持格式的本地视频，文件不能为空或超过 4 GiB",
            "cover": "仅视频可另选封面，请使用不超过 10 MiB 的 JPEG、PNG 或 WebP 图片",
            "video_changed": "上传期间视频已变更，未提交发布任务",
            "upload_receipt": "视频上传回执不符，未提交发布任务",
            "schedule_expired": "定时时间已过，未提交发布任务",
            "job_mismatch": "任务或所属账号不匹配，请核对任务号和账号",
            "invalid_response": "响应无效，请先核对当前状态",
        }.get(str(exc), "参数、文件或响应无效，请检查输入和当前状态")
    except Exception:
        # 不输出异常链、服务端错误正文、文件内容或原始命令行。
        output["error"] = "请求未完成，请先核对当前状态，勿直接重复提交"
    print(codec.dumps(output, ensure_ascii=False))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
