# 菜单与统计

沿用[入口](../SKILL.md)的 `WX`。查菜单、预检和查数据只需服务号操作权限，无需批复坐标。

## 菜单

线上菜单由服务号团队在公众平台后台维护。私有 NBDpsy 仓库中 `seo-geo/content/wechat/menu-baseline.json` 是版本化恢复快照，不能当作待编辑菜单。保持文件名和原始结构，不加时间戳字段，版本看 Git 历史。

读取和预检不依赖私仓。写入前在 NBDpsy 仓库根检查基线路径，优先级为 `--baseline` 指定的绝对路径、`NBDPSY_MENU_BASELINE`、当前目录下的默认相对路径。选中的文件缺失会被拒绝，不自动搜索其他文件。

```bash
python3 "$WX/scripts/menu_ops.py" --get
```

`--get` 遇 `46003` 可正常退出并给 `{"button":[]}`，后台手动配置的菜单仍可能存在。`diff=null` 也不能证明菜单为空或没有变化。看 stderr 和 `baseline_note`，先在后台核对，勿用空骨架覆盖快照。

要预检新菜单，将 `CANDIDATE` 指向单独的菜单 JSON。`python3 "$WX/scripts/menu_ops.py" --apply "$CANDIDATE"` 只打印差异。`--delete` 不带 `--confirm` 仅警示，未确认时 `failed` 和 exit 1 是预期。一级最多 3 个，每个一级下二级最多 5 个，名称分别不超过 4、7 个汉字。文章入口使用台账正式链接，避免草稿链接过期。

只有老板或服务号团队明确要求且批复覆盖此动作时才可写入。向运营复述差异并核对目标。常规写入依次要求基线存在、已提交、与线上一致。若出现差异，先查是后台正常更新、误改，还是基线有本地修改。确认线上版本正确且获准刷新快照时，将 `--get` 结果先另存并验证，确认后再替换快照、按仓库流程提交。不要用重拉快照掩盖误改。

**写之前**，将 `BASELINE` 设为实际基线文件的绝对路径，另存独立、已核对的旧版本 `OLD_SNAPSHOT` 或记录对应的 Git 提交。`--apply` 会改写基线，恢复时不能把已刷新的文件当成旧版。保留当前线上菜单预览和个性化菜单记录，便于人工重建。

**只执行获批的一项**，`APPROVAL` 见入口。

- 覆盖默认菜单用 `python3 "$WX/scripts/menu_ops.py" --apply "$CANDIDATE" --baseline "$BASELINE" --confirm --approval "$APPROVAL"`。
- 恢复默认菜单先用后台记录和版本历史证实 `OLD_SNAPSHOT` 是指定时间的有效版本，无法核实就停止。先用 `python3 "$WX/scripts/menu_ops.py" --apply "$OLD_SNAPSHOT" --baseline "$BASELINE" --restore` 预览。取得恢复专用的新批复后再用 `python3 "$WX/scripts/menu_ops.py" --apply "$OLD_SNAPSHOT" --baseline "$BASELINE" --restore --confirm --approval "$APPROVAL"`。基线必须存在。恢复允许基线未提交、线上与基线不一致，执行前须检查 `git diff HEAD -- "$BASELINE"` 和实际文件内容。不能借恢复跳过正常预检。
- 删除全部菜单用 `python3 "$WX/scripts/menu_ops.py" --delete --baseline "$BASELINE" --confirm --approval "$APPROVAL"`。先告知个性化菜单无法自动恢复，需照快照在后台逐条重建。

`--apply` 成功后会尝试刷新本地基线。核对 stderr 和文件实际变更，回执 `baseline_refreshed` 不能单独证明刷新成功。刷新失败先只读核对线上，再补本地快照并提醒按仓库流程提交，绝不重推。客户端可能缓存约 24 小时，用 `--get` 核实，勿因展示滞后再次提交。

## 阅读、涨粉与导出

`FROM`、`TO` 为包含首尾的 `YYYY-MM-DD` 日期，`MSGID` 取统计中的单篇标识。

```bash
python3 "$WX/scripts/stats_ops.py" --overview --from "$FROM" --to "$TO"
python3 "$WX/scripts/stats_ops.py" --article "$MSGID"
python3 "$WX/scripts/stats_ops.py" --export --from "$FROM" --to "$TO" --out "$EXPORT_FILE"
```

- 用服务端每日快照，可跨区间。数据从 2025-11-01 起，每日 08:30 抓前一天，单篇明细只追踪发表后 30 天。报告注明有效日期，缺快照、`null` 和空列表都不能读成 0，逐项转述 `warnings`。
- `read_finish_rate` 是平台提供的阅读完成率。区间均值读 `averages` 并说明 `how` 的加权口径，勿累加每日比率。`rates` 是按人数字段计算的转化率，缺送达数或原文页阅读时不自行补算，送达情况看 `read_delivery_rate`。
