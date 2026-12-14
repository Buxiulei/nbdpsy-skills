# 公众号封面与正文插图

沿用[入口](../SKILL.md)的 `WX` 与 `MD`。有可复用的本地图时先检查尺寸、内容与授权，无需重生成。只请求配图时交付文件和插入位置，停止在上传微信之前。

## 画幅和张数

| 图片 | 规格 | 构图与交付 |
|---|---|---|
| 封面 1 张 | 居中裁到 2.35:1 | 运营确认 `cover.jpg`。默认生图保留 `cover-raw.jpg` 供重裁 |
| 正文插图 | 3:2 横图，不裁 | 约每 500 个正文汉字 1 张，四舍五入，最少 2 张、最多 10 张。封面另算 |

先把正文汉字数和计划张数告诉运营，如 3500 字配 7 张插图。按概念对比、流程、关键数据和长段落安排位置。正文图每张聚焦一个问题，优先左右对比或水平时间轴，步骤图尽量 3–4 步以内，标签不超过 6 字，解释放在正文。核对图中文字、品牌口径和统计出处。

默认生图脚本的 API 参数固定为 `aspect_ratio="16:9"`，实际画布为 3:2（如 1536×1024 或等比缩小后的 1313×876），验收按实际比例。封面按实际宽度除以 2.35 计算裁后高度，上下约各裁 18%。把人脸、手部和关键道具放在正中水平带，四边留白。封面标题由微信显示，提示词以「画面中不出现任何文字或字母」结尾。要点睛时只在中带放一个词。避免竖版、方图、边框、水印及大块纯色填边。若拿到竖图先查服务是否按横版参数执行。

心理科普画面温和、克制，选窗边喝茶、深夜合上的笔记本、并肩散步等具体场景。避免抱头痛哭、蜷缩墙角、黑白阴影遮脸等刻板苦情画面。

## 风格与稿件格式

先检查 `NBDPSY_XHS_API_KEY`，用同级技能保留的兼容脚本按轮播类型读档。仅用 `--get` 可能读到没有视觉信息的文字版。

```bash
python3 "$WX/scripts/nbdpsy_common.py" secret ensure NBDPSY_XHS_API_KEY
python3 "$WX/../nbdpsy-xiaohongshu-creator/scripts/style_profile.py" --get --kind carousel
```

用 `visual.palette`、`text_color`、`texture` 确定配色、字色与肌理，`visual.character_card` 人物卡整句复用。不要套用竖图的标题布局、分区和密度。将实际 `trace_line` 原样放在配图区块开头，保留套名、版本和读取日期。若档案服务不可用，说明原因，明确标注使用内置默认风格，不伪造留痕。缺生图凭据时只能先写提示词、预览参数或按需用本地模板。

把 `## 配图` 放在稿件末尾。封面与每张插图各自使用行首三级标题和一个完整围栏，编号从 1 起且不重复，脚本仅取标题下第一个围栏。按实际张数补齐。下例中的留痕与提示词需换成该稿的真实内容。

````markdown
## 配图
> 这里放完整的 trace_line

### 封面
```text
按本次风格档案描绘温暖的窗边，人物手握茶杯，主体位于横向画面正中，上下可裁切。不加边框或水印。画面中不出现任何文字或字母。
```

### 插图1 · 两种回应方式
```text
同一人物、同一套色彩与肌理，横向左右对比举手回应和低头沉默两个日常场景。避免竖构图、边框和水印。
```
````

## 默认生图

确认允许使用生图额度。可先加 `--dry-run` 离线看参数。默认输出到稿件同目录的 `images/稿件名/`，稿件名不含扩展名。

1. 只出封面。`python3 "$WX/scripts/gen_gzh_images.py" --md "$MD" --cover-only`。
2. 展示裁后的 `cover.jpg`，确认配色、人物和基调。未获确认不批量生成。复制回执 `anchor_url` 到 `ANCHOR_URL`，把插图编号范围（如 `1-7`）设为 `PAGES`。
3. 只生成选定插图。`python3 "$WX/scripts/gen_gzh_images.py" --md "$MD" --pages "$PAGES" --anchor-url "$ANCHOR_URL"`。省略 `--pages` 会连封面一起生成。
4. `pending` 或 `unknown` 先查队列，已入队仅用 `python3 "$WX/scripts/gen_gzh_images.py" --md "$MD" --job "$JOB_ID" --session "$SESSION_ID"` 补下载，缺 ID 先核实。确定单张失败才用同一锚点重做对应页，不整批重发。

## 本地模板

已提供结构化 JSON 或明确选择模板时可用 `--provider html`。兼容渲染脚本为 `$WX/../nbdpsy-xiaohongshu-creator/scripts/render_cover.py`。每个围栏包含一个 JSON 对象，封面须有 `template`，如 `{"template":"still-life","icons":["headphones","coffee","sprout"],"accent":"cord","baseline":true,"bg":"warm-paper"}`。正文须有 `layout`，取 `compare`、`steps` 或 `define`，按对应模板提供内容。先检查解析和渲染命令。

```bash
python3 "$WX/scripts/gen_gzh_images.py" --md "$MD" --provider html --dry-run
```

实际渲染去掉 `--dry-run`，先加 `--cover-only` 确认封面，再用 `--pages "$PAGES"` 渲染正文。同步执行，不传 `--anchor-url`、`--job`、`--no-wait`，不自动换成付费生成。

## 验收

按回执核实图片数量、文件、比例、文字和 `warnings`。可用 `python3 "$WX/../nbdpsy-content-reviewer/scripts/check_images.py" --dir "$IMAGES_DIR" --canvas landscape` 查画幅（长边至少 1200 像素，比例容差 2%），张数与内容另核对。正文单图最多 1 MB，JPEG 自动压缩后仍超限则先手动压缩。将相对路径写回稿件对应段落，例如 `![](images/post/illus-01.jpg)`。封面单独作为 `--cover`，回到[图文终审与编译](drafts.md)。
