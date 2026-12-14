# 环境和风格档案

沿用[制作入口](../SKILL.md)中的 `T2V` 和 `W`。先建好工作目录，只检查选中形态用到的工具。确认素材可交给对应服务处理，外部调用、付费配音和资产上传均须在授权范围内。

## 本地工具与配音

- 合成用 Python 3、FFmpeg 和 ffprobe。字卡和播客录屏另需 Playwright Chromium，检查中文字体 Noto Sans CJK SC 或配置 `FONT_PATH`。在开发机或专用机运行。
- 按本技能 `.env.example` 的变量名在本机私密配置，避免覆盖已有值。禁止提交 `.env` 或把密码、密钥贴到对话、日志、命令和审查材料中。
- 单段调用 `tts_gen.py` 默认用 edge。正式旁白推荐显式指定 `--engine minimax`，配置 `MINIMAX_API_KEY`，默认模型 `speech-2.8-hd`。选择音色和表演标记前读[旁白规范 §三、§五](narration-spec.md)。更换供应商须核实授权和声线。
- 豆包 V3 用 `VOLC_TTS_API_KEY`，使用 `S_` 开头的复刻音色还需 `VOLC_TTS_APPID` 和声音授权。旧 V1 用 `VOLC_TTS_APPID`、`VOLC_TTS_ACCESS_TOKEN`、`VOLC_TTS_CLUSTER`，勿混用两代音色。

## 仅微电影需要即梦

1. 运行 `python3 "$T2V/scripts/check_env.py"`，检查 JSON 中的 `ready` 和各缺项。必要时经授权加 `--install`，系统密码由用户在自己终端输入。检查通过后再消耗积分。
2. `jimeng_gen.py` 优先取 `--backend auto|server|local`，其次是 `NBDPSY_JIMENG_BACKEND`，默认 auto。只有可信服务可用 `--api-base` 或 `NBDPSY_VIDEO_API_BASE` 指定。auto 有 `NBDPSY_XHS_API_KEY` 且 `GET /api/dreamina-status` 确认 `logged_in=true` 时用服务端，否则可能回退本地。本地执行须有本地权限。限定服务端时先排除会触发本地回退的素材，路径不确定就暂停。
3. 服务端未登录请管理员处理。本地运行 `python3 "$T2V/scripts/dreamina_login.py"`，引导用户打开 `verification_uri` 完成设备授权，约十分钟过期。核实成功状态及 `total_credit`。遇到 `AigcComplianceConfirmationRequired` 由账号本人确认模型协议。不得代签或换账号绕过。
4. 只有接入 OpenMontage 时才需要查看 [Seedance 适配器](../assets/seedance_jimeng.py)。

## 风格档案

设 `SP="$T2V/../nbdpsy-xiaohongshu-creator/scripts/style_profile.py"`。按目标形态读取，例如 `python3 "$SP" --get --form podcast > "$W/style.json"`。明确要沿用上次时用 `--get --last`，再核对 `kind=video` 和 `video.form`。档案为空则省略 `--style`，采用已确认的脚本参数。形态不符须重新选取。显式参数优先于档案，档案优先于脚本默认值。

| form | 如何应用 |
|---|---|
| slideshow | 给 `slideshow_video.py` 传 `--style "$W/style.json"`。读取 canvas、narration 的 engine/voice/speed/model/sentence_gap、bgm 的 source/duck_db、pace 的 head/page_gap/tail 和 motion 的 kenburns/xfade。 |
| podcast | `podcast_gen.py synth` 和 `record_podcast.py` 都传 `--style "$W/style.json"`。前者取 narration 的 voice_f/voice_m/model，后者取 player 的 theme/fade_out。 |
| card | 根据 template 选择 `assets/card-templates/` 的模板。仅 tpl-oneline 的 `build_oneline.py --style` 自动读取 oneline 的 bg/canvas/max_line_chars。配音时显式传 narration 的 voice/speed，按档案手动应用 visual 的配色与纹理。 |
| microfilm | 手动把 look 写到 `direction.md` 第一行，如「子风格：暖雾」。可选暖雾、沉静、晨光，未指定先确认，默认暖雾。ratio、ai_label 写入 `shots.json` 的 video，配音指定 narration 的 engine/voice/speed，配乐指定 bgm.mood。 |

只在明确要求保存时写回。新建可用 `python3 "$SP" --new-profile '我的播客' --kind video --form podcast`，更新用 `--put` 和读取时的 `--base-version`。遇到版本冲突先重读，再合并本次获准的改动。
