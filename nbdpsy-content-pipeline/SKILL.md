---
name: nbdpsy-content-pipeline
description: 协调 NBDpsy 心理科普的多阶段生产和断点续做。用户要围绕同一话题做全套内容、一条龙、内容矩阵，或从官网长文接着做小红书图文和短视频时使用。只写单篇、只审稿、只查发布进度或只拆解对标内容，交对应专项技能。
---

# 内容产线

负责派工、验收和交接。先列用户要的产物与停止点，维护可见任务清单。每项记录输入、当前版本和路径、负责人、审查轮次与回执、待补项、发布状态和任务号。用户给话题即可开始，现有材料经核对可直接接续。

**把制作、验收和对外操作分开。** 做全套默认交付内容。发布、定时、外发素材、使用付费额度须有相应授权。已有授权按原对象、版本和范围执行，条件未变就不重复询问。未要求上线就标记「未发布」，继续其余制作。若用户指定先发布成功再往下做，等回读确认。

## 0 准备

新任务从**内容项目的工作目录**执行。将 `PIPELINE` 设为本技能目录的绝对路径，不切换目录。工具优先取 `NBDPSY_WORKSPACE`，其次取当前项目已有的 `seo-geo/content`，最后才回退到 `~/nbdpsy-content`。

```bash
WS=$(python3 "${PIPELINE:?}/scripts/nbdpsy_common.py" workspace) || exit 1
[[ "$WS" = /* ]] || WS="$PWD/$WS"
export NBDPSY_WORKSPACE="$WS"
```

将解析好的绝对路径 `WS`、原件和交付路径记进任务清单，逐次随派工传给下游。独立实例先沿用同一个 `NBDPSY_WORKSPACE`，再调用各技能。恢复任务直接按交接的绝对路径核对，缺文件或工作区冲突时先查原记录，不从新目录重新推断、迁移或新建同名稿件。

首次使用或环境变化时查依赖，需要平台操作时再查凭据。

```bash
python3 "$PIPELINE/scripts/env_check.py" --profile pipeline
python3 "$PIPELINE/scripts/nbdpsy_common.py" doctor
```

按 `checks` 区分缺项。缺 `NBDPSY_BLOG_API_KEY` 会令 `ready` 和 doctor 的 `ok` 为假，影响官网发文。`xhs_ready` 对应小红书接口，`doubao_ready` 对应可选配音。缺哪项就说明影响，不阻塞无关的本地工作。凭据导入、账号接入和登录见 [nbdpsy-guide](../nbdpsy-guide/SKILL.md)。只查状态，不用 `secret get`，不在聊天、参数或日志里暴露密钥。视频依赖由视频技能自检。

## 1–3 官网长文

- **第 1 步，写稿。** 交 [nbdpsy-seo-artical-creator](../nbdpsy-seo-artical-creator/SKILL.md) 查证和写稿，明确本次先到写作态。交出 `$WS/drafts/{slug}.md` 和同目录 `{slug}.sources.md` 两个绝对路径。正文用 `【引: 作者/机构 年份, 文献简称】`，素材清单缺失、空白或没有核实记录就退回补查证。
- **第 1.5 步，独立落引用。** 新实例按 [SEO 引用落地](../nbdpsy-seo-artical-creator/references/citations.md) 对回清单、合并同源、编号并生成 `## 参考文献` 和 frontmatter `citations`。只处理引用，不改正文措辞。仅清单漏掉的单条可在允许联网时另行核实，补入清单并在报告标注「引用阶段新增、未经第 2 步查证轮」。查不到就列出断言打回，禁止编造来源。
- **第 2 步，独立审长文。** 引用验收通过后把稿件、清单和引用报告交 [nbdpsy-content-reviewer](../nbdpsy-content-reviewer/SKILL.md) 全审，逐条复核新增来源。其他预检失败也交写手处理。
- **第 3 步，按需发布。** 当前版本独立 PASS、确认署名和官网发布范围、SEO 发布前线上预检无 fail 后，按 SEO 技能仅提交指定稿。区分 `published`、`skipped` 和 `failed`，核实 slug 与线上页面。已有稿的更新须单独授权。

### 第 1.5 步的验收与恢复

按 [SEO 引用落地](../nbdpsy-seo-artical-creator/references/citations.md) 实跑 `cite_scan.py --expect-empty`、`lint_markdown.py` 和 `preflight.py`。`N` 取 frontmatter 的 `citations` 实际条数。

- 扫描退出 2 先核路径和文件，缺稿回第 1 步。退出 1 仍有残留或坏标记，回第 1.5 步。退出 0 只证明正文没有残留。
- 还需核对每个 `[[n]](url)` 与文末条目、`citations[n-1].url` 逐字一致，`CITE-MATCH` 和 `RENDER-cite` 均明确通过，缺项不能放行。引用以外的预检错误原样交写手，在第 2 步一并解决。没有引用证据时，从清单与原稿重建核对，不能只凭「写完了」跳级。

## 4–7.5 小红书图文

写作和操作都交 [nbdpsy-xiaohongshu](../nbdpsy-xiaohongshu/SKILL.md)。已有定稿先核文件与回执。以下编号沿用产线的进度记录。

| 步骤 | 要交接的内容 |
|---|---|
| 4 切题与写作 | 交话题、已核事实、可用产品资料和获准使用的经历。重新切题，默认一条第一人称故事。缺真实经历或产品信息就补问，不把长文拆成多篇，不把演绎写成投稿。 |
| 5 审笔记 | 切题和正文交稿前分别由独立实例按 [03 审稿](../nbdpsy-xiaohongshu/references/03-审稿.md) 出逐项回执。正文逐条审 20 项。用户认可后才存定稿，核定稿本身的 SHA256 与回执。 |
| 6 配图 | 按 [04 配图](../nbdpsy-xiaohongshu/references/04-配图.md) 交 `绘图-prompts.md`，一页一个 `text` 块。提示词独立送审。先验首图，再按授权制其余页。只交提示词时注明「成图未验收」，不造封面凭证。 |
| 7 审成图 | 另派实例逐页打开本版原图，按 04 的否决项核图。问题页退重出，整套复核。记录页序、文件版本、来源和用户验收情况。缺图时列缺页，不能用提示词 PASS 放行。 |
| 7.5 按需发布 | 按 [05 发布](../nbdpsy-xiaohongshu/references/05-发布.md) 核历史任务、定稿回执、成图和目标账号，给用户看预览并标「尚未发布」。按 05 §三核当前预览版的「发布吧」授权、账号和立即或定时时间，只提交一次。记录任务号并回读笔记 ID、可见性、话题和链接。账号、凭据或授权缺失时保留待办。 |

## 8–10 视频与交付

8. 把选定的已审内容和有权使用的素材交 [nbdpsy-text-to-video](../nbdpsy-text-to-video/SKILL.md)。按片型执行。微电影按 [分镜确认页](../nbdpsy-text-to-video/references/microfilm.md) 的实际 `html` 路径核对图生镜、参考图顺序和映射，缺图时明确回传路径。不得把带字成图直接当无字参考图。
9. 由独立审稿实例按 [视频清单](../nbdpsy-content-reviewer/references/checklist-video.md) 实看成片。视频技能已按相同标准完成本版独立审查时，核对报告即可。修复后重审最终合成版本。独立 PASS 后按视频技能交人工终审，尚未终审要标待审。
10. 交付实际文件路径、各级 `review-report.md` 与小红书逐版回执、已核实的线上地址，分列未发布、待验收和结果未明项。视频交付本地成片，上传另算。

## 返工与断点

- 每次审查由未参与该产物生产的新实例执行。先给原件、适用规则与来源，不先给写手自评分。缺独立审查就停在待审状态。
- 首次 FAIL 交原生产者定向修复，最多返工 2 次，每次全量复审。第 1.5 和第 2 步共用长文额度。第 3 轮仍 FAIL，保留历次证据并转人工。未通过的产物不交下游。
- 恢复时依次核实实际文件、当前版本回执、剩余返工次数、授权和平台任务。改文或换图后重审受影响的版本。提交后超时、排队、只见成功页或结果不明时，先查原任务和台账，不重发、不换通道。
