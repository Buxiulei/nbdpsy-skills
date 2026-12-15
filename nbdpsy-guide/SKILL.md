---
name: nbdpsy-guide
description: NBDpsy 内容运营工具包的上手、接入和排障向导。适用于「教我用」「能干啥」「帮我上手」「怎么装插件」「怎么登录」「有哪些账号」「怎么发小红书」「拉取分析笔记数据」，以及选择技能、管理风格档案和更新工具包。具体创作与平台操作交给对应技能。
---

# NBDpsy 内容运营上手向导

先判断用户想了解功能、解决接入问题，还是已经指定任务。只问缺少的关键信息。能直接答的问题不用查账号。解释操作、查询结果或演示流程时，不提交发布、发送或删除请求。

## 第 1 步 · 按需检查环境

本向导的命令从 `nbdpsy-guide` 目录运行。脚本来自同一安装目录下的兄弟技能，找不到时先核对实际安装位置。切换技能后，按目标技能的目录重新设置路径。以下是 Bash 示例，Windows 按实际解释器与路径调用。命令里的目标值来自本次用户选择或服务返回。

```bash
COMMON=../nbdpsy-content-pipeline/scripts/nbdpsy_common.py
OPS=../nbdpsy-xiaohongshu-creator/scripts
PUB="$OPS/publish_note.py"
SP="$OPS/style_profile.py"
```

- 首次接入或排查缺凭据，运行 `python3 "$COMMON" doctor`。看本次需要的就绪项，不展示密钥。需要小红书服务时，用 `python3 "$PUB" --self-check` 核对连通性、身份和授权账号，按第 3 步判断结果。
- 安装、导入凭据、处理网络限制（`sandbox allow`）或升级，读[接入与更新](references/setup.md)。升级会覆盖本机技能，需用户明确同意。
- 需要读取、修改、回退个人风格或管理全公司默认配置，读[风格档案](references/style.md)。说清当前用的是个人档案、全公司默认配置还是离线预设。不要把临时要求永久保存。

## 第 2 步 · 选对入口

工具包有 11 个入口，包含本向导和一个兼容目录。只打开本次任务需要的技能。新人只给了话题时，先确认想交付的内容与平台。已有定稿或任务号时，直接进入相应环节。

| 用户要做什么 | 使用哪个入口 |
|---|---|
| 上手、接入、排障、更新 | `nbdpsy-guide` |
| 从话题组织多种内容、分阶段审查和交付 | `nbdpsy-content-pipeline` |
| 官网 SEO 长文、查证、合规与发布 | `nbdpsy-seo-artical-creator` |
| 小红书选题、故事正文、配图、发布、查询、互动与排障 | `nbdpsy-xiaohongshu` |
| 维护旧稿、复用发布与数据脚本 | `nbdpsy-xiaohongshu-creator`，新稿不用旧创作流程 |
| 放映、字卡、微电影或播客视频 | `nbdpsy-text-to-video` |
| YouTube 翻译、配音、字幕、再制作与修订 | `nbdpsy-youtube-transport` |
| 微信服务号排版、草稿、发布、群发、菜单与数据 | `nbdpsy-fuwuhao-operator`，先看下方审批要求 |
| 独立审稿、图片和视频质检 | `nbdpsy-content-reviewer` |
| 分析已有笔记、视频、录屏或音频的内容与结构 | `nbdpsy-content-teardown` |
| 月度战略报告 | `nbdpsy-strategy-report`，仅限有权限的管理员环境 |

用户提到旧的长文批拆、文字版或咨询师推介流程时，先区分维护旧稿和创作新稿。新稿按现行小红书技能从产品、主题或真实经历出发。不要自动恢复旧流程，也不要把创作委托扩展成对外发布。

## 第 3 步 · 小红书接入与分流

先看 `--self-check` 的 JSON。退出码 1 既可能是接入失败，也可能是已接入但暂无可用账号。

| 返回 | 下一步 |
|---|---|
| `ok=false` | 看 `stage`。在 `whoami` 收到 401 才按鉴权失败处理。到 `accounts` 表明身份已验证，先排查账号列表请求。 |
| `ok=true`、`ready=false`（退出码 1） | `account_count=0` 请管理员补授权。若全部在 `need_relogin` 中，按下方流程重登目标号。另看 `accounts`，`error` 稍后复验，`restricted` 需运营本人按平台提示验证身份，不反复登录。 |
| `ok=true`、`ready=true` | 至少一个账号的上次状态为 `valid` 或 `unknown`。确认选中的是目标账号，`unknown` 尚未验活，不能据此承诺能发。 |

### ① 装插件

Chrome 登录插件负责把扫码登录态交给服务端。正常服务端发布、查询和验活无需运营电脑一直开着。仅在首次接入或需要重新登录时安装或检查插件。

运行 `python3 "$PUB" --extension-info`，按返回的 `install_steps` 和 `download_url` 引导运营安装，按要求配置服务地址、凭据及无痕权限。插件版本对比 `extension_version`，服务端的 `version` 另计。记录扫码前的 `server_time`。

### ② 扫码登录

让运营本人在插件对应的浏览器窗口扫码登录。把上一步的 `server_time` 作为 `SINCE`。新账号运行 `python3 "$PUB" --wait-login --since "$SINCE"`，重登旧账号再加 `--account-id "$ACCOUNT_ID"`。

超时且 `done=false`（退出码 1）表示尚未等到登录完成。核对插件、无痕权限及扫码情况，沿用原 `SINCE` 和原账号参数继续查询，避免错过已发生的登录。收到 `done=true` 后用 `python3 "$PUB" --list-accounts` 核对账号名、ID 和授权范围。看不到目标账号时，先请管理员核对授权。

### ③ 已接入的账号

- **薯营家日常运营**，直接问「最近哪些发布失败」「有多少未读私信」「赞和收藏分别有多少」。交给[小红书技能的薯营家指引](../nbdpsy-xiaohongshu/references/08-薯营家.md)，由 Agent 用 CLI 查询，返回结果、异常、任务号和页面链接。明确指定用薯营家发布图文或本地视频时也走该指引，先离线预演，完整预览并获本版授权后才上传。
- **查账号、已发记录、合集、互动和运营故障**，读[小红书运营](../nbdpsy-xiaohongshu/references/07-运营.md)。`cookie_status=valid` 只代表上次检查通过。确需验活时用 `--check-cookie`。检测失败或发布超时本身不能证明需要重新扫码。
- **看数据**，`--notes` 读取账号笔记快照，排名、封面点击率、涨粉率和断档判断见[笔记数据分析](references/analytics.md)。查合集用 `note_ops.py --collections`。
- **常规图文发布、查任务、排障或私密实测**，读[小红书发布](../nbdpsy-xiaohongshu/references/05-发布.md)。只查任务用 `python3 "$PUB" --job "$JOB_ID"`。正式发布先核台账、账号、定稿、图片、话题、可见范围和时间，用 `--note` 配合 `--dry-run` 预演，展示预览并取得发布确认。私密实发也需要明确授权，按该文档的 Chrome 流程核对「仅自己可见」。
- **结果未明时禁止重发**。没有任务号先用 `--list-jobs` 按账号、标题和时间定位。交叉核实原任务、服务台账和创作后台「笔记管理」。超时、失败和单页未查到都不能证明未发布。
- 区分未发布任务撤销和已发布笔记删除。不可逆删除前逐字核对账号、完整标题和数量，得到明确确认。对象有歧义或结果不明时先核实，禁止盲删。
- **旧稿封面或议题合集规则**，查[兼容规范](../nbdpsy-xiaohongshu-creator/references/cover-and-series.md)。发布时 `--collection-id` 会加入该合集，每批按实际账号查 ID，科普稿不得挂到「咨询师简介」。

## 微信服务号审批

操作前读 `nbdpsy-fuwuhao-operator`，能力边界查[服务号能力说明](../nbdpsy-fuwuhao-operator/references/capabilities.md)。使用 `NBDPSY_WECHAT_API_KEY`，AppSecret 留在服务端。先确认封面再批量出插图。草稿操作不代表允许发布或群发。

以下命令真正执行时必须带老板台批复坐标 `--approval <件号>-<选项键>`。**命令跑通不等于已获批准**。脚本只校验坐标格式，执行前要对照批复台账核实对象、选项、当前状态与授权范围。缺少批复或对象不符就停下。

<!-- 受管制命令清单:start -->
- `article_ops.py --publish` 发布上线，不推送粉丝。
- `article_ops.py --mass-send` 即时群发。
- `article_ops.py --delete-published` 删除已发布文章，原链接失效，阅读数据清零。
- `schedule_ops.py --submit-publish` 定时发布。
- `schedule_ops.py --submit-mass` 定时群发。
- `menu_ops.py --apply` 整体覆盖默认菜单。事前用 `--get` 保存基线，恢复也需要批复。
- `menu_ops.py --delete` 同时删除全部个性化菜单，本工具无法还原。
<!-- 受管制命令清单:end -->

具体操作见[发表、定时、群发与台账](../nbdpsy-fuwuhao-operator/references/delivery.md)。定时群发需要草稿 `MEDIA_ID`，已有文章的台账 ID 只能用于即时群发。先不带 `--confirm` 预查群发配额，系统计数未包含后台手动群发。每自然月 4 次，群发不可撤回。即时与定时群发都要逐项确认稿件、受众、时间和当月已用次数，取得明确同意，执行时还须提供 `--confirm` 和 `--note`。

菜单的 `--get` 及不带 `--confirm` 的菜单预检无需批复。任何预检都不能代替执行授权。

已发文章改错要先说明删后重发会换链接、丢失原阅读量，分别核对删除和重新发布的批复。服务号模板消息只用于已发生事件的回执，预约前提醒、催付、催填请用相应短信或小程序订阅渠道。
