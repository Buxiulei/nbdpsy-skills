# nbdpsy-skills

NBDpsy 心理科普内容与运营工具包。Claude Code 和 Codex 可安装同一套 **11 个技能目录**。版本见 [插件清单](.claude-plugin/plugin.json)，改动见 [更新日志](CHANGELOG.md)。

第一次使用可以说「帮我检查工具包，告诉我能做什么」。已有具体任务时，直接说明目标、素材和希望停在哪一步，例如「把这段经历写成一条小红书，先给我看标题和正文」。

## 选择入口

| 想做什么 | 技能 | 交付或操作范围 |
|---|---|---|
| 上手、更新或排查接入问题 | [nbdpsy-guide](nbdpsy-guide/SKILL.md) | 环境检查、凭据配置指引、账号与插件接入、选择对应技能 |
| 围绕一个话题做全套内容 | [nbdpsy-content-pipeline](nbdpsy-content-pipeline/SKILL.md) | 协调官网长文、小红书、配图和视频，按阶段送审，可指定终点 |
| 写官网文章或分发稿 | [nbdpsy-seo-artical-creator](nbdpsy-seo-artical-creator/SKILL.md) | 查证来源，写 SEO/GEO 心理科普长文，处理官网发布或分发改写 |
| 写、改、发小红书，查任务或排障 | [nbdpsy-xiaohongshu](nbdpsy-xiaohongshu/SKILL.md) | 现行内容和操作入口。切题、第一人称故事、配图、审稿、发布与回读 |
| 维护既有小红书脚本和历史素材 | [nbdpsy-xiaohongshu-creator](nbdpsy-xiaohongshu-creator/SKILL.md) | 兼容目录。现行技能仍调用其中的发布、台账和数据脚本，安装时一起保留 |
| 把文稿做成短视频 | [nbdpsy-text-to-video](nbdpsy-text-to-video/SKILL.md) | 从主题、文章或笔记生成画面、旁白和中文字幕，合成竖屏 MP4 |
| 给 YouTube 视频做中文版 | [nbdpsy-youtube-transport](nbdpsy-youtube-transport/SKILL.md) | 处理有权使用的视频，生成配音字幕版或分镜再制作，查询、下载、修订成片 |
| 运营微信公众号 | [nbdpsy-fuwuhao-operator](nbdpsy-fuwuhao-operator/SKILL.md) | 排版、草稿、发布、定时、群发、菜单和数据查询 |
| 审核已有稿件、配图或视频 | [nbdpsy-content-reviewer](nbdpsy-content-reviewer/SKILL.md) | 独立检查事实、合规和交付质量，列出问题与通过条件 |
| 拆解一条参考内容 | [nbdpsy-content-teardown](nbdpsy-content-teardown/SKILL.md) | 从链接或文件整理文字稿、形式分析和可借鉴的创作方法 |
| 复盘月度经营情况 | [nbdpsy-strategy-report](nbdpsy-strategy-report/SKILL.md) | 仅管理员主环境可用。核验经营数据和 KPI，制作战略或运营报告，按授权发布 |

**小红书的两个目录要一起装。** 新笔记按[现行配图工序](nbdpsy-xiaohongshu/references/04-配图.md)制作。需要复查旧工序③的封面和系列规范时，查[旧版封面与系列](nbdpsy-xiaohongshu-creator/references/cover-and-series.md)。已有定稿看[预览与发布](nbdpsy-xiaohongshu/references/05-发布.md)，查任务、核对笔记和排障直接看[运营操作](nbdpsy-xiaohongshu/references/07-运营.md)。

在[薯营家](https://xhs.nbdpsy.com/messages/)看结果，或直接问「最近哪些发布失败，哪些账号需要处理」。现有小红书技能会用 [薯营家 CLI](nbdpsy-xiaohongshu/references/08-薯营家.md) 查询并附任务号和页面链接，执行操作前核对授权。

## 安装与更新

在使用技能的电脑上准备好 Git 和 Python 3。克隆仓库后，在仓库根目录运行对应安装脚本。

```bash
git clone https://github.com/Buxiulei/nbdpsy-skills.git
cd nbdpsy-skills
```

| 目标 | Linux / macOS | Windows PowerShell |
|---|---|---|
| 全部客户端 | `./install.sh` | `.\install.ps1` |
| 只装 Claude Code | `./install.sh claude` | `.\install.ps1 claude` |
| 只装 Codex | `./install.sh codex` | `.\install.ps1 codex` |
| 只装 Agent 标准目录 | `./install.sh agents` | `.\install.ps1 agents` |

Claude Code 读取 `~/.claude/skills/`，Agent 标准目录为 `~/.agents/skills/`。选择 Codex 还会在 `$CODEX_HOME/skills/`（默认 `~/.codex/skills/`）建立兼容入口。Linux 和 macOS 使用符号链接，Windows 复制文件。

安装脚本默认接着运行环境与凭据向导。只复制技能时加 `--skills-only`（Windows 用 `-SkillsOnly`）。也可通过 Claude Code 插件市场安装，之后在本仓库运行 `python3 setup.py`（Windows 用 `py setup.py`）补齐依赖。

```text
/plugin marketplace add Buxiulei/nbdpsy-skills
/plugin install nbdpsy-content@nbdpsy-skills
```

更新前先保存安装目录里自行修改的文件。Linux 和 macOS 可用 `./install.sh --check` 比较副本。更新仓库后重跑对应安装命令，重新打开客户端让技能生效。

## 凭据与工作区

在仓库根目录运行下列命令。Windows 可把 `python3` 换成 `py`。

```bash
python3 shared/nbdpsy_common.py doctor
python3 shared/nbdpsy_common.py workspace
```

按任务开通权限。官网发文使用 `NBDPSY_BLOG_API_KEY`，小红书和服务端视频任务使用 `NBDPSY_XHS_API_KEY`，微信服务号使用 `NBDPSY_WECHAT_API_KEY`。本机豆包旁白可用 `VOLC_TTS_API_KEY` 或已有的 `VOLC_TTS_APPID` 和 `VOLC_TTS_ACCESS_TOKEN`。即梦视频优先走服务器，使用本机 CLI 时再登录。

管理员提供的凭据包可用 `python3 shared/nbdpsy_common.py secret import "凭据包文件路径"` 在本机导入。导入后用 `doctor` 检查，妥善清理临时文件。不要把密钥、Cookie 或凭据包贴入对话、日志或仓库。

通用内容工作区依次取 `NBDPSY_WORKSPACE`、当前目录已有的 `seo-geo/content/`、`~/nbdpsy-content/`。小红书定稿与发布记录按发布操作文档归档，战略报告底稿归入 NBDpsy 主仓库的 `docs/`。

## 审核与发布

- 心理科普保留可追溯的事实依据、必要的求助提示和品牌合规检查。避免夸大疗效、代替诊断或在小红书放站外引流信息。
- 制作、审查、预览和实际发布分开处理。先确认目标账号、最终素材、可见范围和时间。微信建草稿、发布和群发分别授权，私密测试同样需要明确授权。
- 任务超时或结果不明时，先核对任务号、平台台账和实际可见范围。未确认前不要重复提交。生产凭据和后台管理员权限仅供对应的授权操作使用。

## 维护者发版

按 [CHANGELOG.md](CHANGELOG.md) 的记账规则记录每项实质改动。新增功能升次版本，修复升补丁版本，不兼容变更升主版本。同步 `.claude-plugin/plugin.json` 的 `version` 与 `.claude-plugin/marketplace.json` 的 `metadata.version`、`plugins[0].version`。

每个待发布提交的短 SHA 写在更新日志的反引号或代码块内，避免混入无关的十六进制串。纯记账提交可在其提交信息使用 `[no-changelog]`，修改规范也要记账。**完成发版提交后、推送前**运行 `python3 tools/check_changelog_coverage.py`，非零退出时补齐记录再推送。
