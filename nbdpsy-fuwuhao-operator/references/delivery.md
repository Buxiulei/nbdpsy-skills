# 发表、定时、群发与台账

先按[入口](../SKILL.md)核实内容、真实批复、受众与时间。各节为独立选项，不要顺序执行所有命令。所有变量均须来自实际回执或批准记录。`APPROVAL` 仅适用于获批的那一次动作。在本地操作记录中保留批复坐标和执行回执，群发与删除等脚本有些只在本地回显坐标。

## 选择标识

| 值 | 用途 |
|---|---|
| 草稿 `MEDIA_ID` | 发表、直接群发、两类定时任务 |
| 台账 `LEDGER_ID` | 单篇状态、备注、已发表文章的即时群发 |
| 队列 `JOB_ID` | 核实或取消定时任务 |
| 微信 `ARTICLE_ID` | 删除已发表文章，不能用台账 ID、`publish_id` 代替 |

定时发表或群发前，先执行 `python3 "$WX/scripts/schedule_ops.py" --list`，按草稿、动作、时间和受众核对已有任务。不清楚时暂停，不重复排队。已存草稿先用 `python3 "$WX/scripts/article_ops.py" --draft-get --media-id "$MEDIA_ID"` 核对顺序和版本。正文会被置为 `content=null`，必须有对应已审稿证据或在后台预览核实，缺审查则先补齐。

## 发表取链接

只选一个命令。文章和贴图规则相同。API 发表不会出现在公众号主页，用户只要主页时停在草稿交接。

- 立即发表用 `python3 "$WX/scripts/article_ops.py" --publish --media-id "$MEDIA_ID" --approval "$APPROVAL"`。
- 定时发表用 `python3 "$WX/scripts/schedule_ops.py" --submit-publish "$MEDIA_ID" --at "$AT" --approval "$APPROVAL"`。`AT` 使用未来 RFC3339 时间并带时区，北京时间写 `+08:00`。提交前后复述日期、星期、时间和时区，核对回执 `run_at_label`。

## 查进度与台账

```bash
python3 "$WX/scripts/schedule_ops.py" --list
python3 "$WX/scripts/article_ops.py" --ledger --limit 20
python3 "$WX/scripts/article_ops.py" --status --id "$LEDGER_ID"
```

- 定时任务由服务端每分钟检查，公众平台后台查不到。只有 `pending` 且运营要求撤销时可用 `python3 "$WX/scripts/schedule_ops.py" --cancel "$JOB_ID"`。`running` 等待结果，`done` 再核对台账，`failed` 看原因，`cancelled` 已取消，`unconfirmed` 按入口 `45028` 处理，禁止重排。
- 发表异步受理，保存 `ledger_id` 和 `publish_id`。台账 `publishing` 等服务端轮询（约每 5 分钟），`published` 且有 `url` 才交付正式链接，`publish_failed` 读 `fail_reason`，`deleted` 表示已删除。使用 `--offset` 翻页，`--ledger --status published` 可筛状态。后台手动发表或群发可能不入账，须另查后台。
- 需要备注时用 `python3 "$WX/scripts/article_ops.py" --set-note --id "$LEDGER_ID" --note "$NOTE"`，空字符串会清空。只改运营台账。
- 写操作结果未知先核对这些记录，勿重复提交。已送达情况不明时明确告知运营，错误码见[微信错误约定](wechat-oa-spec.md)。

## 推送给粉丝

先确认推送对象。以下示例为指定标签，只有运营明确要求全员才将 `--tag-id "$TAG_ID"` 换成 `--to-all`。即时推送可把 `--media-id "$MEDIA_ID"` 换成 `--ledger-id "$LEDGER_ID"`，二选一。每次定时任务只接受一个 `media_id`。多份独立草稿要合并时，先征得同意再按[多图文建稿](drafts.md)另建一份，最多 8 篇只占一次。

**先预查，不加 `--confirm`**。按即时或定时选一条。

```bash
python3 "$WX/scripts/article_ops.py" --mass-send --media-id "$MEDIA_ID" --tag-id "$TAG_ID"
```

```bash
python3 "$WX/scripts/schedule_ops.py" --submit-mass "$MEDIA_ID" --at "$AT" --tag-id "$TAG_ID"
```

预检提示未确认时 `failed` 和 exit 1 符合预期，未推送、未入队。鉴权、受众错误或配额耗尽（409）则停下。向运营复述本月已用 X/4、目标受众、篇目顺序及执行时间。即时发送可说明按当前台账预计占用第 X+1 条，后台手发可能使实际剩余更少。定时群发按到点执行月份计次，预检读取当前月份，不预占未来配额。跨月或有其他排队任务时，不能承诺这是第 X+1 条，执行时仍要复核配额。

**有明确确认且批复覆盖本次操作后**，只在所选命令末尾追加 `--confirm --note "$NOTE" --approval "$APPROVAL"`，记录谁在何种场景批准。即时看 `msg_id`，定时核对 `job_id`、`run_at_label` 和 `filter` 后查 `--list`。标签受众以 `filter.tag_id` 和 `is_to_all` 为准，通用 `job_type_label` 可能仍写全员。出现 `45028` 时按入口原文通知管理员，配额已计，不能因未确认而重发。

## 删除已发

先查台账核实文章、链接及群发情况。仅预看警示用 `python3 "$WX/scripts/article_ops.py" --delete-published --article-id "$ARTICLE_ID"`，不带 `--confirm` 不发请求。多图文若只删一篇，预检与执行均明确同一 `--index "$INDEX"`。

说明删除将使原链接、菜单引用及外部分享失效，阅读、在看与分享数据无法带到新链接。仅改错字可先让运营核实后台能否编辑。明确获准删除且有对应批复，才在预检命令末尾加 `--confirm --approval "$APPROVAL"`，完成后确认台账状态。重发需另外获批，重新走审稿、建稿和发表流程。
