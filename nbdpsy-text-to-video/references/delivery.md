# 视频和播客的投放与复查

本页适用于已生成的成片，包括 YouTube 中文版。`T2V` 指 `nbdpsy-text-to-video` 目录绝对路径，`W` 为这条片的工作目录。只要求交付时，给本地文件和审查状态即可。生成、打包、上传素材和公开发布各自按已获授权执行。

## 发布前逐项确认

1. 先完成[独立审查与人工终审](../SKILL.md)。核实素材、肖像、声音和商用权限，涉及即梦商业投放先由法务核实授权。再制作片及修订版按 [YouTube 搬运规范](../../nbdpsy-youtube-transport/SKILL.md)在简介附上原文署名。未经允许不对外上传，不把凭据、内部记录和私有素材链接放进文案。
2. 确认具体平台、账号、成片版本、标题、正文、话题、封面、合集、活动、可见范围和发布时间。每个账号单独确认，禁止一稿广播。预演后有变化须重新核对。
3. 先做[工序③ · 封面和议题合集归属](../../nbdpsy-xiaohongshu-creator/references/cover-and-series.md)。单独制作 3:4 竖版封面（1080×1440），核缩略图和同名 `.meta.json` 的真实来源、调色板和版式。单独出图或真实人工确认，禁止代签、复用旧凭证、截帧、取首帧或自造 HTML 替代。合集在目标账号中按名称核准 ID。

## 只打包或交给运营上传

```bash
python3 "$T2V/scripts/video_pack.py" --video "$VIDEO" --title "$TITLE" --text "$TEXT" --cover "$COVER" --out "$W/投放包" --for-upload
```

`TEXT` 为纯文案文件路径。包内有 `video.mp4`、保留原扩展名的 `cover`、标题、文案和 `上传清单.md`。**打包必传封面，包内副本未带凭证**，小红书发布用有同名凭证的原图。`--for-upload` 用 H.264、AAC、SDR 和 1080 短边档降低二次压缩损失，放大不会增添细节。只修不合规编码可改用 `--fix`。转码后复核成片。

退出 0 表示三平台规格与文案检查通过。退出 1 先看错误、逐平台判定和扫词结果。绝对化疗效、引导私信或加微信等须回稿件修改并复审。某个平台超限单独修正，不可忽略目标平台的失败项。

- **视频号、公众号由运营人工上传**。不自动操作浏览器。发前必须核对并记录老板台批复件号与 `option_key`，口头同意须先补录获批。提醒上传者先通读文案，发布后修改受限。只有满足原创条件且获授权方可声明原创。按项目要求不选医疗健康类目，类目不适配先停下核实。发布后登记实际链接和时间。
- 官网视频直链另需授权。使用管理端 `POST /api/admin/blog/posts/upload-video` 时，multipart 的 `file` 显式设 MIME 为 `video/mp4`。不得把视频上传到图片图床，不默认回写博客或改库。

## 小红书视频和播客

仅用 `XHS="$T2V/../nbdpsy-xiaohongshu-creator/scripts"` 下的 `publish_video.py`。使用对应运营凭据和服务端可访问的同机媒体路径，不直调 `POST /api/publish-jobs`，不从浏览器另发一遍。`LEDGER` 指本批 `publish-ledger.md` 的确定路径。接手已有任务先查台账。

### 校验、预演、提交

```bash
python3 "$XHS/publish_video.py" --check-cover "$COVER"
python3 "$XHS/publish_video.py" --note "$NOTE" --account "$ACCOUNT" --video "$VIDEO" --cover "$COVER" --ledger "$LEDGER" --dry-run
```

- `NOTE` 为含标题和「发布文案」的笔记，也可换成 `--title "$TITLE" --content-file "$TEXT"`。核对末尾标签行拆出的 topics，必要时显式用 `--topics`。标题、正文、话题和只能随发布挂载的 `--activity-id` 须一次确认，不能指望发后补改。
- 播客音频用 `--audio "$AUDIO"` 替换 `--video "$VIDEO"`，二者互斥。音频 10 分钟到 2 小时，最多 1 GB。播放器录屏 MP4 走视频。指定合集时同时传 `--collection-id` 和 `--collection-name`。定时用 `--schedule` 传带时区的 ISO 8601 时间，立即发布则省略该参数，禁止传空白。
- **预演单独运行**，不能与复查、补封面、确认封面或其他状态变更混用。核对预演中的 `account`、`schedule_time`、媒体、标题、正文、话题与所有组件，向运营出示预览。拿到该版本的明确发布授权后，只移除 `--dry-run` 提交一次。保存任务号及意图行，定时任务也需核对最终结果。

### 逐条核对，禁止攒到最后

```bash
python3 "$XHS/publish_video.py" --recheck "$JOB" --ledger "$LEDGER"
python3 "$XHS/publish_video.py" --ledger-check "$LEDGER"
```

只认 `published`、`failed`、`canceled` 为发布终态。以下退出码针对正式发布、回读和台账检查，补封面命令另按下节判定。没有拿到任务号时先按账号和台账用 `publish_note.py --list-jobs` 排查。

| 码 | 处置 |
|---|---|
| 0 | 正式发布或回读须确认 published，逐项核对封面、话题、合集、活动等意图与实际。再查台账，只有 `--ledger-check` 也为 0 才能报完成。附任务号和回执、已勾选的台账行或最新线上回读。 |
| 1 | 校验被拒、failed 或 canceled，查失败原因。若为 `cover_failed_publish_aborted`，服务端已重试后整单弃发，无新帖可补封面。人工核定原因和重发授权后方可新建。 |
| 2 | 处理中、超时或 `outcome=unknown`，只按原任务复查，绝不重发。 |
| 3 | 有未满足的意图。已发布的不得重发，按差异处理后再查。正文或话题缺失须交运营裁决，禁止自动删除、重发。 |
| 4 | 台账不存在，缺证据。定位原台账、任务和回执，不可用空台账冒充闭环。 |

### 仅限已授权的存量视频或播客补救

旧帖换封面或收到缺封面告警时，核实原任务、账号、笔记和新封面凭证。新发布不需要该步骤。图文首图即封面，禁止套用。

1. `JOB` 为原发布任务号，`NOTE_ID` 为平台笔记 ID。执行一次 `python3 "$XHS/publish_video.py" --fix-cover --job "$JOB" --cover "$COVER" --ledger "$LEDGER"`。保存返回的 `component_job_id` 为 `CJOB`，这是本次补封面任务号。轮询中断或状态未知只复查，严禁重跑补封面。
2. 查 `ledger_remedy.recorded`。即使退出 0 且 `applied_cover=true`，若 `recorded=false` 仍要先定位原台账，核对任务对应关系，运行 `python3 "$XHS/publish_video.py" --record-remedy "$CJOB" --job "$JOB" --ledger "$LEDGER"` 补登，确认已登记。补登只更新索引。
3. 运行 `python3 "$XHS/publish_video.py" --recheck "$JOB" --ledger "$LEDGER"`，核对线上回执中 `remedies.verified.cover` 正是本次 `CJOB`，表明服务端确认 `applied.cover=true`。确认笔记封面生效并复查台账。任务号不符、结果缺失或尚未证实成功时，禁止恢复公开。
4. **先修封面，后核可见性。** 恢复公开是独立操作。仅当证据表明系统自动转私密（`operator_id=0`）、未被运营另行下架、封面已实际修好且人工批准恢复公开，才可运行 `python3 "$XHS/note_ops.py" --set-visibility --account "$ACCOUNT" --privacy 0 --note-id "$NOTE_ID"`。故意设私密或来源不明的笔记保持原状。
5. 立即执行 `python3 "$XHS/note_ops.py" --note "$NOTE_ID"`，核 `permission_code == 0`，null 或接口 success 均不能证明已公开。自动保护只触发一次，恢复后记录人工复查结果。
