---
name: nbdpsy-xiaohongshu-creator
description: 兼容旧版小红书稿件及共享工具。仅在复核旧 post-NN.md 批次、核对视频或播客封面凭证、排查旧脚本输入和风格档案时使用。旧创作流程已停用。
---

# 小红书旧稿与共享工具

旧版创作流程于 2026-10-28 停用。保留本目录供其他技能调用脚本、模板和历史规格。收到新任务时按下表直接转到相应指南，跳过旧稿规则。

| 任务 | 读哪份指南 |
|---|---|
| 新笔记、修改新稿、审稿或配图 | [小红书](../nbdpsy-xiaohongshu/SKILL.md) |
| 正式图文发布、明确授权的私密测试、结果回读 | [05-发布](../nbdpsy-xiaohongshu/references/05-发布.md) |
| 账号、任务查询、排障、已发笔记管理、数据与互动 | [07-运营](../nbdpsy-xiaohongshu/references/07-运营.md) |
| 视频、播客与对应发布流程 | [短视频](../nbdpsy-text-to-video/SKILL.md) |
| 视频封面、旧稿封面、凭证报错或议题合集归属 | [封面与合集](references/cover-and-series.md) |

## 兼容工具

从本目录运行命令，例如 `python3 scripts/publish_note.py --help`。图文调用 `publish_note.py`，视频和播客调用 `publish_video.py`，已发笔记用 `note_ops.py`。正式发布遵循相应指南的审批、预览、提交和回读要求。只查旧稿时不发稿、不改线上记录。不能因超时或回执不明重复提交。

### 先读风格档案

复核旧稿先查 `00-overview.md`，按原套名和版本用 `style_profile.py --version "$VERSION" --profile "$PROFILE"` 回读。需要当前档案时用 `--list-profiles` 查套名，`--get --kind carousel` 查图文，`--get --kind typeset` 查旧文字版。视频按短视频指南选档。

在 `00-overview.md` 开头保留脚本返回的 `trace_line` 原文，如 `风格档案：<套名> v<N>（本人档案，读取于 YYYY-MM-DD）`。区分本人档案、默认配置和内置兜底。不要把兜底写成已核实的版本。旧文字版重现排版时将完整档案输出文件传给 `typeset_longimage.py --style`。

### 工序③ · 封面产出凭证

一篇一张封面，先看图并按[来源字段与验收步骤](references/cover-and-series.md)核对同名 `.meta.json`。执行 `python3 scripts/publish_note.py --check-cover "$COVER"` 只验凭证。批量顺带生成的封面可能收到以下提示，只有看过该图的本人可给已有凭证补签，禁止代签或伪造。

> 封面凭证 P01.meta.json：封面凭证是批量顺带产出的（cover_only=false 且无人工确认戳）：先跑 --confirm-cover <路径> --confirmed-by 你的名字 补确认，或用 --cover-only 重新单出该篇封面

### 存量批次复核

按原批次文件和当时规则复核。旧资料中的步骤号只用于追溯，不恢复旧写作流程。

- 旧稿 `post-NN.md` 的目标词、信息密度档位及参考样本查 `00-overview.md`、`_shared/style-card.md`，参见[旧笔记规格](references/xiaohongshu-spec.md)、[样本卡](references/reference-mimicry-spec.md)与[旧稿审查清单](../nbdpsy-content-reviewer/references/checklist-note.md)。`count_xhs.py`、`check_compliance.py` 供旧稿核查。`fetch_post.py` 取官网博客原文。
- 旧配图查[插图规格](references/illustration-spec.md)与[版式库](references/layout-gallery.md)。`gen_images.py` 读取含 `## 配图轮播` 的旧格式稿件。先核 `--dry-run`，不得把新稿的绘图提示文件直接当旧稿提交。首图通过后用 `--pages 2-` 配 `--anchor-url` 只生成内页，避免覆盖已确认的封面。
- 旧文字版和推介批次分别查[长图排版](references/longform-typeset-spec.md)、[咨询师推介](references/counselor-note-spec.md)。使用真人照片前核授权和适用范围。
