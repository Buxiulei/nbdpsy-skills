# 预检、审稿与官网投递

沿用[入口](../SKILL.md)的 `SEO`、`MD`、`SLUG`。只交本地稿时完成相应检查即可。以下投递方式互斥，按授权选一项，禁止整段顺序执行。

## 预检和审稿

产出或修订后先运行 `python3 "$SEO/scripts/preflight.py" "$MD"`，正式投递前还要在最终版本完整运行联网检查。

```bash
python3 "$SEO/scripts/preflight.py" "$MD" --online
```

- 两轮均需无 `fail`，按 `checks[].fix` 修正再复跑。引用编号、链接或标记问题回[引用落地](citations.md)。正文汉字口径以预检 R1 为准，`count_hanzi.py` 单跑还包括 FAQ 和参考文献。
- 联网轮增加文献可达性、博客内链目标与标签库检查。受限或网络失败可能只报 `warn`。逐项核实 `warn`、`manual`，明确给出取舍依据。尤其查数字和专家原话是否属实、首段能否独立回答问题、有无可验证的细节、两份 FAQ 是否一致。网络受限不能标为已查。
- 先按[长文规格](pillar-spec.md)复审内容、格式与品牌，再以受困扰读者视角检查是否会被误导、是否至少有两处能直接照做的行动。核对题目、署名、危机声明和网页字段。
- 单独使用推荐交 `nbdpsy-content-reviewer` 独立审查。流水线必须按其[文章审查清单](../../nbdpsy-content-reviewer/references/checklist-article.md)独立审查通过，附上引用报告和待核项。修订后重新核查受影响的证据和终稿。

## 选择投递模式

脚本默认使用生产服务 `https://database.nbdpsy.com`，命令行 `--api-base` 优先于 `NBDPSY_API_BASE`。核对目标环境。连 `--dry-run` 也会在本地查找凭据。

```bash
python3 "$SEO/scripts/nbdpsy_common.py" secret ensure NBDPSY_BLOG_API_KEY
```

看 stdout，空表示已配置，打印键名表示缺失，两者都可能 exit 0。缺失时可用 `doctor` 排查，管理员通过管理后台「博客 → API Keys」提供配置包，在本机执行 `python3 "$SEO/scripts/nbdpsy_common.py" secret import "$PACKAGE"`。不要把密钥或配置包内容写入对话、终端记录或仓库。

| 目标 | 命令和影响 |
|---|---|
| 仅演练请求 | `python3 "$SEO/scripts/publish_post.py" --file "$MD" --dry-run`。请求体在 stderr，stdout 会含 `dry_run=true`，即使列入 `published` 也未发请求 |
| 官网后台存草稿 | `python3 "$SEO/scripts/publish_post.py" --file "$MD" --draft`。会真实入库，需获准，清理由后台处理 |
| 新文上线 | `python3 "$SEO/scripts/publish_post.py" --file "$MD"`。默认 POST，直接发布，署名按 frontmatter、`--author`、胡佰亿的顺序取值 |
| 更新旧稿 | 先看[存量修订](revisions.md)，经明确授权后才加 `--update`，使用 PUT。默认会设置 `status=published`，避免把旧草稿意外上线 |

单篇始终带 `--file`。只有明确授权整个目录且逐篇通过检查时才用 `--drafts-dir "$BATCH_DIR"` 替代。省略两者会处理整个工作区 drafts 目录，自动排除 `*.sources.md`，其余 Markdown 可能全部提交。

## 核实回执与交接

1. 按 slug 分别检查 `published`、`skipped` 和 `failed`。新建时已存在的 slug 会跳过，不自动加 `--update`。失败时先核实目标现状，特别是超时、解析错误或批量部分成功，勿整批重投。
2. 确认真实请求成功、目标 slug 在 `published` 中、对应 `status=published` 且无 `dry_run=true`。脚本的 `status` 由命令参数生成，须再核对实际网页或获授权的后台状态。未核实时只报告 API 已受理，不能确认上线。交付 ID 和 `https://www.nbdpsy.com/blog/$SLUG`，提醒管理员复核网页及署名，必要时在后台修改或下架。后台草稿核对仍为草稿后仅报告已入库。搜索推送由服务端处理。
3. 更新后网页可能有约 5 分钟缓存。持续不一致按[全字段核对](revisions.md)排查。用户把发布成功设为后续前提时，必须确认实际回执再继续。已授予包含发布的整条流水线权限可直接执行，不重复征求同一授权。
