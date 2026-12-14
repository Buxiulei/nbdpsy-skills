# 微电影制作

沿用[入口](../SKILL.md)的 `T2V` 和工作目录 `W`。先按[环境检查](setup-and-style.md)确认即梦后端、积分、音色和素材权限。先定脚本、分镜和动态样片，再提交付费镜头。返工按原任务编号定位，保留能复用的产物。

## 1. 整理输入

小红书笔记用下列命令，核对输出镜数与原稿页数，逐项处理缺提示词和缺正文的警告。已有去文字版参考图可加 `--images-dir "$W/images"`，按 `P01.png` 或 `P1.png` 匹配。不要把带字的轮播成图喂给视频模型。

```bash
python3 "$T2V/scripts/parse_note.py" "$NOTE" --out "$W/shots.json"
```

长文和通用文本按意思分节，手工建立同名计划。故事种子先按[编剧规范](screenwriting-spec.md)定稿，保证 `video.source_text` 可追溯，设 `video.ai_label` 为「AI生成·情节演绎」，末句旁白也要说清故事是虚构的。

## 2. 写分镜，核对参考图

先读[镜头设计](cinematic-direction.md)和[旁白规范](narration-spec.md)。在 `shots.json` 中记录 `video.title`、`video.ratio`、`video.ai_label`。选一种结构，编号从 1 起，补零到两位命名文件。**同一份计划不要同时放 shots 和 beats**，各脚本读取顺序不同。

| 形态 | 旁白、镜头与文件 |
|---|---|
| 默认电影化 v3 | `beats[]` 每条含 `index`、`narration_text`，对应一段录音。`segments[]` 每条含 `index`、`beats`（如 `[1,2]`）、`operation`、`prompt`、按需的 `image` 或 `images` 和第 4 步更新的 `gen`。每段一次生成，按 beat 切镜。检查所有 beat 按顺序恰被覆盖一次。 |
| 明确要求简版 v1 | `shots[]` 每镜含 `index`、`narration_text`、`subtitle`、`operation`、`prompt`、`duration`，图生另填 `image_prompt`、`image`。每镜一条录音、一个视频。 |

开头一秒建立动作或反差。按镜头设计的四段公式和时间戳写提示词，每镜分列景别、构图、运镜、画面动作和潜台词。以光源、色调和物理动作造气氛，每个 beat 至少一次景别变化和一个看得见的抑制动作。服务端提示词最多 2000 字符。明确「画面中无任何文字、无对白」，中文字在后期上屏。[品牌标识](../assets/brand/brand-logo.md)使用内置矢量版本。

- 默认文生 `text2video`，图生要显式设 `operation`。文生与多模态的生成画幅在每镜或每段设 `ratio`，默认 9:16。仅设置 `video.ratio` 不会传给逐镜请求。
- `image2video` 用无字首帧，画幅随图，别另传画幅。提示词只写运镜与微动作。`image_prompt` 可取笔记「视频参考图提示词」。
- `multimodal2video` 按 `images` 数组顺序用 `@图片1` 等指代。同一角色可给 2–3 张独立视角。Seedance 2.5 最多 30 图，2.0 最多 9 图。默认 `seedance2.5`、720p，单段 4–30 秒。2.0 系列单段 4–15 秒。

### 给运营分镜确认页

`render_storyboard.py` 只读取 `shots[]`。简版设 `BOARD="$W"`。v3 设 `BOARD="$W/review"`，另建 `$BOARD/shots.json` 供预览，复制 video，把每个 beat 展开为一条 shot，保留其索引、旁白、对应段的提示词和参考图信息。已有参考图保留绝对路径，新图按预览记录的 page（缺省用 index）命名。多图段另列顺序与引用。勿把预览数组写进生产计划。

```bash
python3 "$T2V/scripts/render_storyboard.py" --workdir "$BOARD"
```

给出返回的 `html` 绝对路径，核对 `shots` 和页序。v3 默认生成 `$W/review/review-storyboard.html`。纯文生可继续。新回传的参考图统一放在确认页提示的 `$BOARD/images/`。缺参考图时，获准且宿主支持生图就逐镜按 `image_prompt` 出无字竖图，默认 3:4。若不能生图，**在对话中给全套逐镜提示词与每张的实际保存路径**，简版首图为 `$W/images/P01.png`，v3 首图为 `$W/review/images/P01.png`。停在这里等运营回复「图片好了」，未齐不配音。

```bash
python3 "$T2V/scripts/render_storyboard.py" --workdir "$BOARD" --attach-images "$BOARD/images"
```

核对 `attached`、每张图和刷新后的确认页。v3 需按映射把确认结果写回正式 `segments[].image` 或 `images`，核对路径、顺序与 operation。通过[旁白预检 §九](narration-spec.md)后再配音。

## 3–4. 按实测录音定时

每个 beat 或简版 shot 单独跑第一行，`NN` 从 01 起，逐一核实 `narr-NN.mp3` 和逐句 `.mp3.cues.json`。不要用 `--plan` 的零起点三位文件名。全部齐后运行第二行。示例采用 v3 和 2.5，简版或 2.0 用默认上限 15。

```bash
python3 "$T2V/scripts/tts_gen.py" --engine minimax --timed --text "$LINE" --out "$W/narr-$NN.mp3"
python3 "$T2V/scripts/sync_durations.py" --shots "$W/shots.json" --audio-dir "$W" --max 30
```

v3 的 gen 为段内各录音实测秒数之和加每个 beat 0.3 秒后向上取整，检查至少 4 秒。有缺音、超限或 `ok=false` 就先补音或拆分并重算。改旁白、音色或语速后必重做对应录音与时长同步。

电影化版在花积分前必须看动态分镜。用 FFmpeg 按录音时长循环每镜静帧，统一分辨率、帧率和音频规格后顺序拼接，检查节奏、动作与旁白。单镜可用 `ffmpeg -loop 1 -i "$STILL" -i "$W/narr-$NN.mp3" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$W/preview-$NN.mp4"`。文生可用分镜草图。确认节奏后再提交。

## 5–6. 提交、取回与切镜

先查积分并确认预算，单批只提交一次，保存首次回执。服务端可上传本地图，即使指定 server，含音视频参考或图片上传失败的镜头仍可能切到本地。仅允许服务端时只使用已获准的远端参考图或纯文生。`--max-credits` 仅约束服务端，本地先独立核算。示例中 `BACKEND` 为已确认的 server 或 local。

```bash
python3 "$T2V/scripts/jimeng_gen.py" credits --backend "$BACKEND"
python3 "$T2V/scripts/jimeng_gen.py" batch --backend "$BACKEND" --plan "$W/shots.json" --out-dir "$W" --submit-only --max-credits "$BUDGET" > "$W/submit_ids.json"
```

逐条保存 `results[]` 的 `submit_id`、实际 backend 和 index，服务端另记 `batch_id`，v3 另记 `segment` 和 `target_name`。脚本内部用 `client_ref` 去重，重新执行 batch 会生成新的请求标识。返回的 index 从 0 起，不能直接用作文件序号。按实际后端分别取回，可并行等候。超时或 querying 继续查原 ID，保留回执，禁止盲目重提。

```bash
python3 "$T2V/scripts/jimeng_gen.py" fetch --backend "$BACKEND" --submit-id "$ID" --out-dir "$W"
```

查 `videos[]` 下载结果，按目标名归档，记 `credit_count` 实耗。v3 核齐 `segment-NN.mp4`，运行 `python3 "$T2V/scripts/cut_assemble.py" --workdir "$W"` 产出 `shot-NN.mp4`。简版直接归为 `shot-NN.mp4`。逐镜查人物、动作、首尾帧和乱码，只重做失败段。

## 7–10. 配乐、清单、合成与审片

```bash
python3 "$T2V/scripts/gen_bgm.py" --duration "$SECONDS_TOTAL" --out "$W/bgm.mp3" --mood calm
python3 "$T2V/scripts/build_manifest.py" --workdir "$W"
python3 "$T2V/scripts/compose_video.py" --manifest "$W/manifest.json"
```

配乐也可选 warm 或有授权的外部音乐。清单生成后核对 `ok`、缺件、逐句 cues、AI 角标和时长，再合成 `final.mp4`。字幕优先用 cues，再取 narration_text，最后才是 subtitle。不要把重要声明单独写在 subtitle。按[声音检查表](audio-checklist.md)实测混音，按[成片验收](../SKILL.md)逐条独立审查和人工终审，返工后重做受影响的下游步骤。
