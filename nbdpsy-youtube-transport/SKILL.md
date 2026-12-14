---
name: nbdpsy-youtube-transport
description: 将单条 YouTube 视频搬运为中文配音和字幕版，或对平面图形视频做分镜再制作。也用于按任务号查询、下载或修订已有再制作成片。原创文稿转短视频用 nbdpsy-text-to-video。
---

# YouTube 视频中文版

先分清用户要做新片、修改成片，还是查进度。**已有任务先查，禁止因超时或状态未知而重复提交。** 本技能交付成片和相关文件，发布另走确认与审核。

## 选择操作

以下命令从本技能目录运行。把示例任务号和链接换成用户指定的值。每次只选一个操作。

| 用户目标 | 命令或去向 |
|---|---|
| 查任务、取回已有成片 | `python3 scripts/transport_video.py --job 42` 查询一次。没有任务号时用 `--list` 查当前账号的任务。 |
| 保留原片画面，翻译、中文配音并烧录中文字幕 | `python3 scripts/transport_video.py --url "https://www.youtube.com/watch?v=VIDEO_ID"`，默认 `--mode transport`。 |
| 重写台词、重新绘制画面 | `python3 scripts/transport_video.py --url "https://youtu.be/VIDEO_ID" --mode remake`。仅限卡片、几何动画等平面图形，真人出镜勿用。 |
| 给已完成的 remake 改稿 | `python3 scripts/transport_video.py --revise 42 --instructions "把最后一句改成祝你今晚睡个好觉"`。核对 `parent_job_id`、`edit_plan` 和新 `job_id`，用子任务号查进度或继续修订。 |
| 只分析内容，或用自己的文稿从头制作 | 分别转到[内容拆解](../nbdpsy-content-teardown/SKILL.md)或[文本转视频](../nbdpsy-text-to-video/SKILL.md)。 |

新建只收 `youtube.com/watch?v=视频ID` 或 `youtu.be/视频ID` 单片链接。脚本会规范化 HTTP、移动版和音乐版网址。收到 Shorts、频道页、播放列表页、缺少视频 ID 或非 YouTube 链接时，说明所需格式，先不提交。

## 提交前

- 使用创建任务的运营账号。运行 `python3 scripts/nbdpsy_common.py doctor`，只看视频接口所需的 `xhs_ready`。它说明本机已配置 `NBDPSY_XHS_API_KEY`，服务端仍会校验权限。缺博客凭据不会阻止视频任务。
- 缺少密钥或返回 401 时，请管理员提供运营接入配置包。经授权在本机运行 `python3 scripts/nbdpsy_common.py secret import creds.txt`，不在聊天、日志或仓库展示密钥。默认服务为 `https://mcp.nbdpsy.com`。只使用管理员确认过的 `NBDPSY_VIDEO_API_BASE` 覆盖地址。网络受限时按宿主权限处理，未经授权不改放行名单。
- 任务会把链接交给服务端处理。确认素材使用范围允许该操作。**成片、字幕、逐字稿等链接均为免鉴权公网链接**，只交付给指定接收人。素材要求私密时，先说明限制并暂停上传或提交。

## 进度与恢复

新建可指定 `--voice`、`--max-resolution`（默认 1080）和 `--no-burn-subtitles`。服务端负责转写、翻译、配音、音画同步和品牌标识。默认约每 30 秒轮询一次，搬运等待上限 1800 秒，再制作和修订 4500 秒。用 `--wait-timeout 秒数` 调整等待时间，或用 `--no-wait` 先取任务号。

读取标准输出 JSON，进度和诊断在标准错误。**退出码 0 也可能只表示已排队。**

| 状态 | 下一步 |
|---|---|
| `pending`、`running`、`unknown` 或轮询超时 | 保存并告知 `job_id`，间隔约 30 秒用 `--job` 复查。若提交时连接中断且未收到 ID，先用 `--list` 核对，未确认前不重建、不重跑。 |
| `failed` | 核对 `error` 和 `hint`。修订返回 400 时检查父片模式或细化修改意见，409 时检查父片是否完成、产物是否仍在。403 或 404 先核对账号、权限和任务号。 |
| `completed` | 核对 `products.video_url` 与用户要求的文件。缺少成片链接时按原任务复查，不能报交付成功。 |

`--retry 42` 会重跑已失败或已完成的任务，`--delete 42` 会删除任务。仅在用户明确要求且核对任务号和状态后执行，运行中不做这两项操作。只查进度或补下载用 `--job`。

## 交付和发布

交付任务号、成片链接和用户需要的附件。中英字幕及双语逐字稿分别取 `transcript_zh_srt_url`、`transcript_en_srt_url`、`transcript_bilingual_url`。再制作另可取 `storyboard_url` 核对分镜，修订记录在 `meta_url` 指向的元数据的 `revision` 字段。

需本地文件时运行 `python3 scripts/transport_video.py --job 42 --download`，默认保存到工作区的 `video/job-42/`，可用 `--out-dir` 指定目录。逐项核对 `downloaded`，单个下载失败不影响其他文件，无须重做视频。

**对外发布前**核对素材授权、字幕、配音和品牌声明。再制作及其修订版须在发布简介附上元数据中的 `attribution` 原文，缺失时先补齐，重要成片交人工终审。仅在运营确认目标账号、内容并明确授权发布后，按[视频投放与验收](../nbdpsy-text-to-video/references/delivery.md)执行。小红书还须落实[封面与合集](../nbdpsy-xiaohongshu-creator/references/cover-and-series.md)，不得跳过审核、预览和发布回执核对。
