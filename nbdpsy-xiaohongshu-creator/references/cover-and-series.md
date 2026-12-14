# 封面与合集

视频、播客及旧批次复核用第一节。各渠道核验封面凭证用第二节。第三节用于复核旧稿议题归属或执行已确认的合集安排。新图文按[配图](../../nbdpsy-xiaohongshu/references/04-配图.md)和[发布](../../nbdpsy-xiaohongshu/references/05-发布.md)执行，不套用旧稿文案和版式要求。

以下命令以 `nbdpsy-xiaohongshu-creator/` 为工作目录。大写变量由当前任务提供。

## 工序③ · 封面

小红书视频和播客单独制作 3:4 竖版封面（1080×1440）。成片画幅与封面画幅分开确定，禁止用视频截帧代替。每篇依次完成文案、稿件审查、排版和验收。复核历史稿件只查原有证据，不补造留痕。

### 文案与审稿

- 文案与排版分给两位执行者。文案由独立代理逐篇完成，提供源材料、读者处境、故事线和内容判据。文案任务不附字数、字号、字高、折行、安全区的数值，也不附排版规格。
- 交付金句、结果和补充信息，逐条自评是否说完整、主题可复述、有值得传播的句子、读者能认出自己的处境。按[插图规格 §2-b](illustration-spec.md)检查张力、事实边界、自明性和信息量。副题要回答「然后呢」，个别安排不能放大为通用承诺。反例见[封面审改记录](cover-notes-shilu.md)。
- 旧批次的 `00-overview.md` 在「封面文案步派单留痕」下逐篇记录任务说明原文。旧稿审查的生效日期与例外按[旧稿审查清单](../../nbdpsy-content-reviewer/references/checklist-note.md)判定。内容审过再排版。

### 排版与验收

1. 遵循[插图规格 §2-c](illustration-spec.md)。从金句选取放大的片段作为 `hero`，完整金句放在 `subtitle`，其余支撑句放在 `steps`，落款放在 `footer`。署名长文拆解的旧封面需核真人头像授权与身份行。头像和身份行属于图形元素，单独检查。
2. 先调版式、留白、换行和截取位置。确需缩短时只做不改变原意的调整，保留论点、关键原句、事实、数字、人群限定、专业术语、合规表述和读者视角。再删就会改意时退回文案，并说明尝试过的版式与实测问题。
3. 旧稿改字需在 `00-overview.md` 的「封面改文案留痕」逐项记录原文、改后文字和具体测量依据。同步回写 `post-NN.md` 的 P1 论点行与页面文字，重做合规检查。逐字对照 `cover.json` 的 `hero`、`subtitle`、`steps`、`footer`。只改 JSON 会漏审上图文字。`check_hero_trace.py` 只提供提示。
4. 用 `render_cover.py` 渲染后看 `gates_ok` 和每条 `warnings`。排除红色告警再验图，退出码 0 或 `ok=true` 不能代替视觉验收。检查主字字高占画布高度 9%–13%、220 px 缩略图可读、底部 10%–15% 避开关键文字、头像与身份行无遮挡。旧轮播先验首图，确认后再出内页。

## 封面产出凭证

图文首图即封面，禁止传 `--cover`。视频、播客发布时必须用 `publish_video.py --cover` 指定独立封面，`--fix-cover` 仅用于已授权的历史补救。最终图片旁必须有同名 `.meta.json`，如 `01.jpg` 配 `01.meta.json`。核真实来源、图片主名和 `style_profile` 对象的 `套名`、`version`。凭证早于图片时核实是否换图。换图后须重新出具凭证，禁止挪用旧凭证。

| `source` | 核验要点 |
|---|---|
| `gen_images` | 实际生成的 `job_id`、`session_id`，以及含色值和具名版式的 `prompt_excerpt`。单独出封面用 `gen_images.py --note "$POST" --cover-only`。 |
| `manual_confirmed` | 真实的 `confirmed_by`、`confirmed_at`，以及含色值和具名版式的 `prompt_excerpt`。 |
| `render_cover` | 渲染产物中的图名、`template`、`palette`、`layout`。凭证校验对 `gates_ok` 异常仅警告，仍须查实际渲染。 |
| `typeset_longimage` | 旧文字版确定性排版的 `cover_file`、`theme`、`palette`。本来源免单出确认。 |

色值写实际 `#RRGGBB`。具名版式为通栏大字压顶、左字右图分栏、留白场、色块压条、上图下字·真人照。除旧文字版确定性排版外，核 `cover_only=true` 或真实人工确认。只有实际看过该图的确认人可用 `--confirm-cover "$COVER" --confirmed-by "$REVIEWER"` 给已有凭证补签。

```bash
python3 scripts/publish_note.py --check-cover "$COVER"
```

## 议题合集归属

旧稿核 `post-NN.md` 的 `议题合集` 与 `00-overview.md` 是否一致。按目标账号定位、该篇主要议题和目标词归一类，交叉主题能说明理由即可。咨询师推介只进「咨询师简介」，科普稿不得误入。无对应合集写 `—`，提示缺项并跳过挂载，不擅自新建。新图文仅执行已确认的合集安排。

| 旧批次议题 | 核对正文主旨 |
|---|---|
| CPTSD | 长期创伤反应、情绪闪回、高警觉与康复 |
| 原生家庭 | 童年经历、亲职化与代际影响 |
| 亲密关系 | 关系中的追逃、冷淡和背叛等综合议题 |
| 恋爱脑 | 关系中失去自我、患得患失 |
| 依恋类型 | 焦虑型、回避型与依恋互动 |
| 讨好型人格 | 不敢拒绝、过度照顾别人 |
| 社恐 | 社交焦虑、安全行为与社交耗竭 |
| 焦虑 | 预期担忧、心慌与身体警觉 |
| 内耗 | 反刍、自我攻击、拖延和完美主义 |

这张表只用于旧稿对照。实际合集以该账号当前列表为准。稿件记名称，执行时按名称精确匹配 ID。同名不唯一时先核清，禁止跨账号复用 ID。笔记合集与播客栏目分开核对。

```bash
python3 scripts/note_ops.py --collections "$ACCOUNT"
python3 scripts/note_ops.py --read-components --account "$ACCOUNT" --note-id "$NOTE_ID"
```

- **发布时加入合集**。图文 `publish_note.py` 仅传 `--collection-id`。视频 `publish_video.py` 可同时传 `--collection-id` 和 `--collection-name`。加入合集与引用另一篇笔记是不同操作。
- **已发布笔记换合集**。先核实当前组件及授权。一篇只归一个合集。用 `note_ops.py --set-components --account "$ACCOUNT" --note-id "$NOTE_ID"`，先用 `--remove-collection-id`、`--remove-collection-name` 移出原合集，确认移出后另一次用 `--collection-id`、`--collection-name` 加入新合集。移出与加入不能合单。
- **验收**。核每一步的 `applied`、`failed` 与组件回读。台账缺少组件列，无法证明挂载结果。只完成移出就记录未完成项。结果不明时先查现状，禁止重放整单。
