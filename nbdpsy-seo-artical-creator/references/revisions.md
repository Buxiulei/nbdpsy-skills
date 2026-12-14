# 修订线上文章与批量清理

适用于已有文章的修改、批量合规修订及线上页面与本地结果不一致。先确认获准修改的范围、目标状态和最新线上版本。保留原稿及改前证据，不拿旧本地快照覆盖管理员修改。

## 1. 先定位影响范围

单篇按真实 slug 识别。全站清理按[文章审查清单 S1 / S2](../../nbdpsy-content-reviewer/references/checklist-article.md)查线上库所有可承载文案的字段，含 `content_markdown`、`faq`、`citations`、`meta_description`。记录文字别名、纯数字、连字符和空格等变体。不要把库口令写进命令。

仅在已有授权的生产只读 psql 会话使用下列查询。`pattern` 用 psql 的 `\set` 或 `-v` 传入本次正则。用值匹配并返回命中列，避免打印全文或敏感原始数据。

```sql
SELECT p.id, p.slug, string_agg(e.k, ', ' ORDER BY e.k) AS hit_columns
FROM blog_posts AS p
CROSS JOIN LATERAL jsonb_each_text(to_jsonb(p)) AS e(k, v)
WHERE e.v ~ :'pattern'
GROUP BY p.id, p.slug
ORDER BY p.id;
```

全站任务另查前端硬编码，例如 `rg -n -g '*.tsx' -g '*.ts' -g '*.rs' -g '*.md' -e "$PATTERN" "$REPO"`。报告范围外发现，不能越权顺改。

没有数据库权限时，核查所有目标页的原始 HTML。先验证状态及 `ld-post-$SLUG` 确认是目标页，保留 script、JSON-LD 和 meta 属性再扫全文。外部博客 GET 接口可能缺 FAQ 与引用，不能据此宣称全字段为零。只验证到页面时明确报告覆盖边界。

## 2. 核实更新内容

将线上现值与本次修改合并，核对正文、FAQ、引文、署名和状态。修改问答时同步正文 FAQ 与 frontmatter `faq`。仅限本地或没有密钥时交付本地变更与未验证项，跳过以下投递命令。`--update` 只改实际发送的字段，但默认会发送作者和状态。遗漏 `faq` 或 `citations` 会保留旧内容。缺少必要的最新值时先补齐。按[字段映射](pillar-spec.md)做本地预演。

- 保持后台草稿用 `python3 "$SEO/scripts/publish_post.py" --file "$MD" --update --draft --dry-run`。
- 更新已上线文章用 `python3 "$SEO/scripts/publish_post.py" --file "$MD" --update --dry-run`。

检查 stderr 请求体中的目标字段和值、其他字段无意外变化、stdout 有 `dry_run=true`。再按[预检与审稿](publishing.md)通过当前稿检查。取得对应目标和状态的授权后，仅去掉所选命令的 `--dry-run`，草稿务必保留 `--draft`。逐篇核实，失败或结果不明先停下查明。

## 3. 验收

在授权后台回读实际状态与修改字段，特别核对草稿仍未上线和 FAQ 完整。没有回读条件就标明未核实。按相同条件复扫。全库清理需附去敏的查询命令、变体、范围和零命中输出。部分修改只报告获准范围和残留。更新后页面仍有旧值，先排查遗漏文章或列、正则覆盖和实际 payload，再判断约 5 分钟的网页缓存。不得用等待缓存替代证据。
