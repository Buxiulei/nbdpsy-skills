# 读取与维护风格档案

从 `nbdpsy-guide` 目录运行，`SP=../nbdpsy-xiaohongshu-creator/scripts/style_profile.py`。涉及风格时先分清本次临时偏好、个人档案和全公司默认配置。只读、临时试用、永久保存分别处理。用户没要求保存时不要改档案。

## 选对一套

先用 `python3 "$SP" --list-profiles` 看现有名称、形态和默认项。只按本次需求选一条读取命令。

| 目标 | 命令 |
|---|---|
| 当前默认 | `python3 "$SP" --get` |
| 用户点名 | `python3 "$SP" --get --profile "$NAME"` |
| 特定形态 | `python3 "$SP" --get --kind carousel`。`carousel` 表示图文，`typeset` 用于旧文字版档案。 |
| 视频子形态 | `python3 "$SP" --get --form "$FORM"`。放映、字卡、微电影、播客分别用 `slideshow`、`card`、`microfilm`、`podcast`。 |
| 用户说「按上次」 | `python3 "$SP" --get --last`。它读取本机记录，记录失效会回到服务端默认项。先检查是否回退。 |

`--last` 与点名、形态参数互斥。成功读取选中套可能更新本机上次选择，用户要上次风格时先查 `--last`。同名、改名或切换账号后核实实际返回。找不到指定套、返回 `profile=null` 或形态不符时，先说明情况并确认可用选择，不要用另一套执行写操作。

按返回的 `say` 回读，给用户看实际套名、版本和关键差异。只讲有值的项目，如底色、配色、人物、语气、结构、文字密度或视频设置。需要审核留痕的流程原样保留 `trace_line`。

- `exists=true` 表示个人档案，核对本次用哪套。
- `exists=false` 时列出的可能是公司默认项。问「你还没有自己的风格档案，先用默认配置，可以吗？」公司默认更新时尚未建档的人会随之变化。
- 读取失败时说明没取到在线档案。仅在对应创作技能允许时，明说本次采用内置预设，之后再核对。不能据此推断档案不存在，也不能凭离线值覆盖线上。

## 建档和管理个人套

首次建档会让用户从实时跟随默认配置转为独立管理，先解释影响并取得明确同意。需要保留当前各套时运行 `python3 "$SP" --init-sets`，按默认配置建立个人套，已有同名项会跳过。完成后重查列表和目标套。

| 用户意图 | 选用的命令 |
|---|---|
| 新建图文套 | `python3 "$SP" --new-profile "$NEW" --kind carousel` |
| 新建视频套 | `python3 "$SP" --new-profile "$NEW" --kind video --form "$FORM"`，先确认片型 |
| 改名 | `python3 "$SP" --rename-profile "$OLD" "$NEW"` |
| 切个人默认 | `python3 "$SP" --set-active "$NAME"` |
| 删除个人套 | `python3 "$SP" --delete-profile "$NAME"` |

新建时可二选一追加 `--from "$SOURCE_NAME"` 复制本人同形态同片型的套，或 `--file "$SINGLE_JSON"` 导入一个套的内容。未指定来源时采用脚本提供的初始内容。保存从参考图提取的风格前须得到明确同意并确认套名。

删除前逐字复述套名，说明内容和历史版本会一并移除，获得明确确认再执行。最后一套不能删除。新建、改名、删除、切默认均没有版本锁，不传 `--base-version`。重名、只剩一套等业务拒绝按具体原因处理。执行后核对 `profiles` 和 `active_profile`。

## 修改或回退个人套

**整套覆盖。** 多套时先确认哪套，读、写、查历史和回退始终用同一个 `--profile "$NAME"`。

1. 用 `python3 "$SP" --get --profile "$NAME"` 保存当前全量及其 `base_version`。保留原版本以便对照，向用户说明所改项目并确认。
2. 修改时仅替换同一套完整 `profile` 中获准改动的字段。用 `python3 "$SP" --put "$FULL_JSON" --profile "$NAME" --base-version "$BASE" --note "$CHANGE"` 提交。不要只发局部字段或把多套装进一个文件。
3. 回退时先用 `python3 "$SP" --versions --profile "$NAME"` 列历史，按 `has_more` 用 `--limit`、`--offset` 翻页。用 `python3 "$SP" --version "$N" --profile "$NAME"` 预览，明确将丢失的字段，确认后重新读取当前版。若版本已变，重新比对。运行 `python3 "$SP" --rollback "$N" --profile "$NAME" --base-version "$BASE"`。`N` 为目标历史版本，`BASE` 为该套当前的 `base_version`。回退会生成新版本。
4. 两种写入都要核实目标套、版本和 `dropped_keys`。该列表仅比较顶层和二级键，出现时改动已经生效。立即说明丢了什么，若误删，从写入前的版本取回字段，合入最新全量并确认后再写。仅重读新版无法恢复已丢字段。

## 公司默认配置

先核实问的是全公司的默认内容，还是个人默认套。公司默认只有运营管理员可以修改，会影响所有尚未建立个人档案的人。已建档的人继续使用个人版本。

1. 用 `python3 "$SP" --get-default > "$BACKUP"` 单独留底，确认读取成功并核对备份内容。`--get` 可能读到个人档案，不能作为这份备份。
2. 默认配置不进个人版本历史，无法用 `--rollback` 恢复。以 `--get-default` 的完整配置为基础单独生成 `DEFAULT_JSON`，与个人档案分开。确认管理员授权、影响范围和完整差异，提交前复核线上配置没有被别人改过。
3. 运行 `python3 "$SP" --admin-default "$DEFAULT_JSON" --note "$CHANGE"` 完整覆盖，完成后用 `--get-default` 回读。此操作无版本锁，不能靠 `--base-version` 防冲突。403 时说明需要管理员权限，不换身份重试。

## 异常处理

- `--put` 或 `--rollback` 遇到版本冲突（退出码 3）时，重新读目标套，合并最新差异并确认后再写，禁止原样重试。
- 退出码 1 看具体业务拒绝、权限或服务错误，2 表示未能访问服务，4 表示命令用法有误。写操作超时或回执不清时先回读，核实是否已生效。不要把读取时的离线降级用于写操作。
- 报「工具包版本过旧」时查[接入与更新](setup.md)。不要为绕过报错修改档案结构。
