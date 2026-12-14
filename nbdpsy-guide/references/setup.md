# 接入、更新与故障判断

从 `nbdpsy-guide` 目录运行，`COMMON`、`PUB` 的脚本位置见[向导入口](../SKILL.md)。只做与用户目标有关的检查。网页聊天环境没有本机文件或终端权限时，说明需要能访问实际安装目录的客户端。

## 先分清哪一项缺失

`python3 "$COMMON" doctor` 检查本机配置和安装标记，不验证服务端授权。只告知用户哪些项已就绪、哪些需要补齐。

| 返回项 | 判断 |
|---|---|
| `ok` | 官网发文所需的 `NBDPSY_BLOG_API_KEY` 是否齐全。缺少时仍可做不依赖发文的任务。 |
| `xhs_ready` | 是否配置 `NBDPSY_XHS_API_KEY`。要自动发布、读取风格或搬运 YouTube 时检查。 |
| `wechat_ready` | 是否配置 `NBDPSY_WECHAT_API_KEY`。请管理员在生成配置包时勾选服务号权限。 |
| `doubao_ready` | 是否有豆包语音凭据。缺少时向视频技能确认可用的配音方式。 |

- 已经可用就继续，不要求重发凭据。缺凭据或确认鉴权失败时，请管理员提供相应接入包。小红书服务身份用 `python3 "$PUB" --self-check` 核实，目标账号授权另查 `--list-accounts`。
- 用户委托导入时，用本机受限文件保存完整配置包，避免写进仓库或聊天记录。临时文件仅当前用户可读。运行 `python3 "$COMMON" secret import "$BUNDLE"`，核对实际导入的键名和跳过项，再跑 `doctor`。导入会覆盖同名配置，零项写入不能报成功。清理自己创建的临时副本，不删除用户原件。不要打印凭据值。
- 只有确定 Claude Code 沙盒拦截了所需域名且获准调整设置，才运行 `python3 "$COMMON" sandbox allow`，按返回提示重启。普通超时先区分本机网络与服务故障。账号登录失效、权限不足和沙盒拦截分开处理。

## 更新工具包

用户明确要求更新、升级或安装最新版就已授权。仅询问版本、看到「工具包版本过旧」或发现版本标记缺失时，先说明更新会覆盖本机技能及其行为指令，等用户同意。遇到本地定制或安装漂移，先保留差异，不能通过强制覆盖丢掉用户改动。

1. 查 `doctor` 返回的版本和提交。版本标记缺失不代表技能不可用。同一版本可有不同提交。
2. 常规更新运行 `python3 "$COMMON" update`。它从官方仓库发现含 `SKILL.md` 的 `nbdpsy-*` 目录，覆盖 `~/.claude/skills` 和 `~/.agents/skills` 下对应目录。已指定可信本地仓库时可用 `python3 "$COMMON" update --source "$REPO"`。源目录和安装目的地必须分开。
3. 只更新单一客户端、Windows Codex 实拷贝，或旧安装缺少 `update` 时，从可信仓库根目录运行对应官方安装器。Linux/macOS 用 `bash install.sh codex --skills-only`，Windows PowerShell 用 `.\install.ps1 codex -SkillsOnly`。目标可按需换成 `claude`、`agents` 或 `all`。首次安装需配置依赖时省去仅装技能的选项。仓库和安装方式见[官方安装说明](https://github.com/Buxiulei/nbdpsy-skills#一键安装)。
4. 不能执行时说明具体障碍，必要时引导用户在本机终端运行官方安装器。不要手写替代复制脚本，也不要用强制参数绕过保护。

核对退出状态、`ok`、`skills`、`dests` 和实际加载目录的 `SKILL.md`。部分失败要说清已更新和未更新的目录。用户级凭据、个人档案不随技能覆盖。提醒用户重启客户端加载新版。Chrome 登录插件独立更新，按 `--extension-info` 返回的版本和步骤核对。
