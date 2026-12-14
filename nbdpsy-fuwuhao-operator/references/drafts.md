# 微信图文与贴图建稿

沿用[入口](../SKILL.md)的 `WX`、`MD`、`OUT`。以下命令按目标单独运行。图文先审稿、编译再建稿。贴图直接走本页末节。

## 只看版式

使用 Markdown 原稿，外部编辑器导出的 HTML 要取回原文重新编译。`md2wechat.py` 依赖 `mistune>=3`。本地排版演示无须凭据，不上传图片，也不会执行外审。

```bash
mkdir -p "$OUT"
python3 "$WX/scripts/md2wechat.py" "$MD" --dry-run --html-out "$OUT/preview.html"
```

交付时说明预览图链接未经微信转换，`preview.html` 不能建稿。只要排版预览就在此结束。

## 图文定稿

1. 正文图片用相对于稿件的路径，例如 `![](images/post/illus-01.jpg)`。封面 `COVER` 单独传入，不插正文。缺图按[配图规格](gzh-illustration-spec.md)完成。`## 配图` 及之后全部内容会被外审和编译剥掉，必须放在全文最后，危机声明和参考文献放在它前面。
2. 执行入口第 2.7 步。先检查 `DEEPSEEK_API_KEY`，只发送已获准的脱敏文稿。审核会剥掉 frontmatter，若标题只存在那里，用含同名 H1 的审核副本覆盖标题。图中文字另做目检。外审针对翻译腔、术语、语气与标点，只给建议。逐条记录原文和采纳或驳回理由，防止改坏引文，修订回源稿。长稿按小节分段，exit 2 时按告警定位未审段，拆分补审直至全文覆盖。
3. 确认允许上传图片后再运行实际编译。正文图 jpg/png 每张至多 1 MB，封面永久素材至多 10 MB。

```bash
mkdir -p "$OUT"
python3 "$WX/scripts/md2wechat.py" "$MD" --cover "$COVER" \
  --html-out "$OUT/content.html" --out "$OUT/compiled.json"
```

- 核对 `outcome`、`html_path`、`images`、`thumb_media_id`、`title` 与所有 `warnings`。指定 `--html-out` 时 stdout 里 `html=null` 正常，完整内容在文件内。落盘失败先检查已上传项，不重复传图。
- 标题取 frontmatter 的 `title` 或首个 H1，正文不重复。检查 HTML 仅含内联样式、图片都已换为微信 `mmbiz` 链接，排除 `class`、`id`、样式标签、脚本、iframe、定位属性和残留加粗星号。正文 HTML 须小于 2 万字符、1 MB，超限先分篇。外链可能无法点击，逐项告知运营。

## 建稿与更新

先与运营核对标题、作者、摘要及顺序。单篇 `TITLE`、`THUMB_ID` 来自编译回执，`AUTHOR`、`DIGEST` 取核实后的署名和摘要。

```bash
python3 "$WX/scripts/article_ops.py" --draft-add --content "$OUT/content.html" \
  --title "$TITLE" --author "$AUTHOR" --digest "$DIGEST" --thumb-media-id "$THUMB_ID"
```

多图文改用 `python3 "$WX/scripts/article_ops.py" --draft-add --articles "$MANIFEST"`，不再传单篇参数。`MANIFEST` 指向 JSON 数组文件，1–8 篇逐篇审稿编译。首篇为主图文，`content` 填本机可读取的 HTML 文件路径，使用绝对路径避免工作目录歧义。

```json
[
  {"title":"主图文标题","content":"/path/a/content.html","author":"署名","digest":"摘要","thumb_media_id":"封面素材ID"},
  {"title":"副图文标题","content":"/path/b/content.html","thumb_media_id":"另一封面素材ID"}
]
```

草稿返回 `media_id`。查看时不打印全文。只改已获授权的字段，图文下标从 0 起。正文有改动就重新终审和编译。

```bash
python3 "$WX/scripts/article_ops.py" --draft-get --media-id "$MEDIA_ID"
```

确认选中正确草稿与篇目后，可用 `python3 "$WX/scripts/article_ops.py" --draft-update --media-id "$MEDIA_ID" --index "$INDEX" --content "$OUT/content.html"` 更新该篇正文。

## 贴图或小绿书

复用获准的图片和纯文本发布文案。核对标题、图内文字、事实与品牌合规，不传 HTML 或 Markdown。文案最多 1000 字，超过 800 字留意折叠。图片 1–20 张 jpg/png，`IMAGES` 可为目录（按文件名排序）或逗号分隔的有序路径列表。上传前逐张核对，首图为封面，2:3 竖图留意列表 3:4 裁切。

```bash
python3 "$WX/scripts/article_ops.py" --draft-add-newspic --title "$TITLE" \
  --text "$TEXT_FILE" --images "$IMAGES"
```

核对 `image_order` 和 `media_id`。贴图不支持 `--draft-update`，要修改需经授权重建草稿。要进主页贴图栏，交给运营在后台发表。若明确要链接或群发，再按[发表和台账](delivery.md)办理。
