---
name: nbdpsy-text-to-video
description: 把文本、官网博客、小红书笔记或心理科普选题制成微电影、字卡短片、轮播放映或双人播客视频。也用于即梦 Seedance 生成、视频返工、成片打包和授权后的投放。已有 YouTube 视频的翻译搬运走 nbdpsy-youtube-transport。
---

# 从文稿到视频

先确认原稿或选题、目标形态、用途和交付范围。默认交付本地 MP4。已有成片只打包或处理发布回执，直接读[投放与复查](references/delivery.md)。批量制作先确认篇目和积分预算，已有任务先查记录。

## 选一条制作路线

| 用户想要的结果 | 必读与首个产物 |
|---|---|
| 笔记、文章或主题做成有旁白的剧情短片 | [微电影制作](references/microfilm.md)与[镜头设计](references/cinematic-direction.md)。默认电影化分段，先交分镜确认页。明确要简版才用单层分镜。 |
| 一句话编成有悬念的故事 | 先按[编剧规范](references/screenwriting-spec.md)核实论据、完成 `script.md` 与内部自检，再接入微电影。演绎和事实要能区分。 |
| 口播驱动动效文字 | [字卡短片](references/card-video-spec.md)。先定稿和版式，再按真实语音时间轴渲染。连续稿用 oneline，逐词卡点用 kinetic。 |
| 复用现有轮播图，逐页放映 | [轮播放映](references/slideshow-video-spec.md)。先核 R4、页序和图内自足，再跑 `slideshow_video.py --dry-run`。每页配一段口播，3:4，不叠加遮挡信息图的字幕。 |
| 长文改成双人对谈，带播放器画面 | [播客制作](references/podcast-video-spec.md)。先写双人逐字稿，做独立首听、复述和三轮审校。区分播客音频和录屏 MP4。 |

`T2V` 指本技能目录的绝对路径。用 `python3 "$T2V/scripts/nbdpsy_common.py" workspace` 找内容工作区，每条片单建 `videos/<slug>-<编号>/`，下称 `W`。多条片分别记录素材来源、稿件版本、任务号、审查和交付结果。

## 制作前

1. 按[环境与风格档案](references/setup-and-style.md)核实本次用到的工具、账号、声音授权和对应形态的风格。仅在开发机或专用机运行本地合成，不在生产服务器安装渲染环境。凭据缺失按说明引导配置，不收集 sudo 密码，不把密钥写入命令、对话、日志或仓库。
2. 先过[旁白与屏显规范](references/narration-spec.md)。写稿以讲清楚为先。定稿前做外置审校和逐条裁决，普通口播按该文 §二，播客按播客规范 §②。审校未完成只交审阅稿或工程样片，不能当作正式片。
3. 按稿型运行 §九的 `check_narration.py`。核实钩子、场景、收尾三句原文。超 100 汉字是节奏提示，未读到正文或结构自证失败须修正。字卡的像素检查、微电影的实测时长校验各自独立。
4. 按选定路线制作。生成、付费配音和素材上传限于已授权范围。保留任务编号，超时先复查。改稿、换音色要重做受影响的音轨和时间轴。

## 成片验收

- 按[声音检查表](references/audio-checklist.md)在最终文件上复测响度、真峰、旁白与音乐压差。检查黑帧、断音、声画同步、读音和屏显断句。按形态检查每页或每镜，避免拿轮播图中原有的字当生成画面的乱码。
- 每条成片交独立子代理使用 [nbdpsy-content-reviewer](../nbdpsy-content-reviewer/SKILL.md) 的[视频清单](../nbdpsy-content-reviewer/references/checklist-video.md)审查。至少实看、实听首中末三处，附时间点、检查结果和证据。形态规范要求逐页查时仍需逐页查。不得自审。FAIL 只重做相关片段，再合成、复审。缺证据不能记 PASS。
- 独立审查 PASS 后仍须人工终审。逐条核对事实、引语和出处，不下诊断、不承诺疗效。危机相关内容按审查清单核求助提示和必要声明。检查 AI 生成标识、人物肖像、音乐及素材授权，正式商用前核对授权范围。故事片还要核对 `video.source_text`、可见的演绎角标和收尾旁白中的虚构说明。
- 交付时给出成片绝对路径、实测时长与尺寸、审查状态和未完成项。若待人工终审，明确标为待审。

## 需要投放时

出片不包含公开发布授权。先走[工序③ · 封面和议题合集归属](../nbdpsy-xiaohongshu-creator/references/cover-and-series.md)，再按[成品包、发布和补救](references/delivery.md)核对审批与账号。视频号、公众号由人上传，发前核老板台件号与 `option_key`。小红书视频和播客必须通过 `publish_video.py` 带 `--cover` 提交，禁止直调发布接口。状态未知只复查，逐条核回执，`--ledger-check` 返回 0 才能报闭环。
