# 服务号运营 · 端点清单与微信侧硬约束（运行时速查）

> **这不是需求真源**。需求与设计的唯一真源是 NBDpsy 主仓库的
> `docs/superpowers/specs/2026-08-02-fuwuhao-operator-design.md`（服务端行为、数据表、scheduler 任务、
> 部署次序都在那儿）。本文只放**skill 运行时要查的事实**：调什么端点、微信侧有哪些绕不开的限制、
> 错误码怎么读。两边打架时以主仓库 spec 为准。

## 一、我们自己的端点（`{base}` 默认 `https://database.nbdpsy.com`）

鉴权：请求头 `Authorization: Bearer <NBDPSY_WECHAT_API_KEY>`，服务端按 scope `wechat:operate` fail-closed 校验
（key 有效但没这个 scope → 403，找管理员补勾权限，不用换 key）。

### 受控透传

| 端点 | 说明 |
|---|---|
| `POST /api/external/wechat/proxy` | `{path, body}`——把请求转给微信开放接口，服务端注入 token。**path 必须在白名单内**，否则 403 |

透传白名单（第一版）：

- **菜单**：`/cgi-bin/menu/create`、`/get`、`/delete`、`/addconditional`、`/delconditional`、`/trymatch`、`/cgi-bin/get_current_selfmenu_info`
- **草稿**：`/cgi-bin/draft/add`、`/get`、`/update`、`/delete`、`/count`、`/batchget`
- **素材**（只读 + 删）：`/cgi-bin/material/batchget_material`、`/get_materialcount`、`/del_material`
  （⛔ **`get_material` 刻意不在白名单**：图片/语音素材回的是裸二进制，服务端强制 JSON 解析会误报
  「解析微信响应失败」，把好好的素材说成坏了。要查素材一律用 `batchget_material`，它带 url。）
- **发布**（只读）：`/cgi-bin/freepublish/get`、`/getarticle`、`/batchget`
- **统计**：前缀 `/datacube/` 全放（全部只读）

**不在白名单**（走专门端点或彻底禁止）：`freepublish/submit`（走 `/publish`，要落台账）、
`freepublish/delete`（走 `/article-delete` 高危端点）、`message/mass/*`（走 `/mass-send` 高危端点）、
`clear_quota`（每月仅 10 次，禁止 skill 触达）。

菜单写操作、草稿 add/update/delete、素材 del 会被服务端记结构化日志（谁、什么路径、摘要）。

### 专门端点

以下用于核对服务响应。执行操作走[技能入口](../SKILL.md)与[投递流程](delivery.md)规定的脚本。立即和定时发布、立即和定时群发、删除已发、菜单写入均需真实批复及 `--approval`。请求体表只描述接口，不能代替脚本检查与授权。

| 端点 | 行为 |
|---|---|
| `POST /api/external/wechat/publish` | 脚本传 `{media_id, approval}`（标题跟着草稿走，发布时改不了）→ 提交发布，台账插 `publishing` 行，返回台账 id |
| `POST /api/external/wechat/upload-image` | multipart，转发 `media/uploadimg`，返回 **mmbiz URL**（正文配图用；jpg/png ≤1MB） |
| `POST /api/external/wechat/upload-material` | multipart，`type=image\|thumb`，返回**永久 media_id**（封面用） |
| `POST /api/external/wechat/mass-send` | **高危**：`{article_ledger_id 或 media_id（二选一）, filter（**必填**）, confirm, note}`。`filter` = `{"is_to_all":true}` 或 `{"is_to_all":false,"tag_id":N}`——**服务端不给默认值**，漏填直接拒（防的就是「漏填 = 悄悄全员群发」），且**参数校验先于配额预检**，所以 `confirm:false` 的预检调用也必须带 filter。`confirm≠true` 时**不发**，只回本月配额现状；台账记 `msg_id` / `mass_sent_at`。**配额已用满 → 409**（`{success:false, error, quota_used, quota_total}`），这道闸**排在 confirm 预检之前**——配额满时不会先回一句 `success:true` 的假绿预检，带不带 `confirm` 都是 409 |
| `POST /api/external/wechat/article-delete` | **高危**：`{article_id, index?, confirm}`。`confirm≠true` 只回警示；执行后台账标 `deleted` |
| `GET /api/external/wechat/ledger` | `?status&limit&offset` 本系统台账分页，后台手动发表另查公众平台记录 |
| `GET /api/external/wechat/ledger/:id` | 台账**单行直查**。「刚提交那条现在怎么样了」是最高频的一问，行数一多就翻不到，别用列表翻页找。id 不是整数 → 400；查无此行 → **404，且响应体是 JSON**（`{success:false, error}`，不是 axum 的裸文本） |
| `POST /api/external/wechat/schedule` | `{job_type: publish\|mass_send, run_at(RFC3339 带时区), payload}` 入定时队列；`mass_send` 型同样要 `confirm`+`note`，`payload` 里带 `media_id` 与 `filter`（受众跟着任务进队列，到点原样用），入队即校验配额、执行时二次校验 |
| `GET /api/external/wechat/schedule` | `?status` 队列查询。状态共**六**态：`pending` / `running` / `done` / `failed` / `unconfirmed` / `cancelled` |
| `POST /api/external/wechat/schedule/cancel` | `{id}`，**仅 pending 可取消** |
| `GET /api/external/wechat/stats` | `?stat_type&from&to&msgid` 查每日快照（本地聚合，**支持跨任意区间**）。`stat_type` **必填**且必须在六词表内，否则 400：`getusersummary`（用户增减）/ `getusercumulate`（累计关注）/ `getbizsummary`（内容概况）/ `getarticleread`（按篇阅读）/ `getarticleshare`（按篇分享）/ `getarticletotaldetail`（按篇详细，含逐日）。后三个按篇挂 `msgid`，前三个是账号级（`msgid` 为空） |

服务端异步节奏：发布状态每 **5 分钟**轮询一次微信；定时队列每 **1 分钟**扫一次；统计快照每日 **08:30** 抓前一天。

## 二、微信侧硬约束（绕不开，设计已兜住，但话术要说对）

| 约束 | 对运营意味着什么 |
|---|---|
| 换 token 有 **IP 白名单**，只认生产服务器固定出口 IP | 本机永远不直连微信；`40164` 只能找管理员核对白名单 |
| AppSecret 不下发 | 运营电脑上没有、也不需要微信凭据，只有个人 API key |
| 微信 API **没有原生定时参数** | 服务端队列到点执行，查 `schedule_ops.py --list` 核对 |
| **发布(freepublish) ≠ 群发(mass)** | 发布不推送粉丝、不占次数；群发**每自然月仅 4 次**。⚠️ **两者都不可逆**——差别在推不推送、占不占配额，⛔ 不在能不能反悔 |
| 台账月计数只统计**经本系统**的群发 | 公众平台后台手动群发不计入，实际剩余可能更少——复述配额时必须带上这句 |
| **已发布文章无修改 API** | 改 = 删 + 重发 → 换链接、阅读清零 |
| `freepublish/batchget` **查不到已群发文章** | 本系统发出的查台账，后台手动发表查后台记录 |
| 正文是 **HTML 白名单沙盒** | 无 `class` / `<style>` 标签 / JS / `iframe` / `position`；图片必须先 uploadimg 换 mmbiz URL。故排版只走 `md2wechat.py` |
| 自定义菜单**客户端缓存约 24h** | apply 成功不等于粉丝立刻看到；让运营取消关注再关注可即时验证 |
| 菜单结构上限（微信官方文档） | 一级最多 3 个、每个一级下二级最多 5 个；一级名 ≤4 汉字、二级 ≤7 汉字，超出以 `...` 显示 |
| `datacube` 跨度上限 1~30 天不一、**次日 8 点后才稳**、新口径数据**仅 2025-11-01 起**、无单篇过滤参数 | 当天数据查不到属正常；跨区间查询由服务端快照兜住 |

第一版**明确不做**：留言评论管理、个性化菜单、模板消息/客服消息/订阅通知、带参二维码、素材库清理工具。

## 三、错误契约

微信侧错误**原样透出**：`{success: false, wechat_errcode, wechat_errmsg, hint}`。

服务端 5xx 另带 **`sent` 判别位**：`false` = 请求根本没转到微信（确定没生效，归 `failed`）；
`true` 或**字段缺失**（旧版服务端）= 已发出、结果不明，归 `unknown`。判据只认显式 `false`——
把缺失也当成「没发出去」会正好搞反最贵的那一侧（可能已群发却报确定失败，诱导再发一次）。

非幂等动作（发布 / 群发 / 删除）的败相按**这次到底成没成、能不能确定**分两种（脚本实现契约）：

| 败相 | 什么情况 | 信封 / 退出码 | 处置 |
|---|---|---|---|
| **结果未确认** | 拿不准生效没有。线索：**请求已发出**后出岔——读响应超时、连接断、服务端 5xx（未带 `sent:false`）、响应解析失败；外加唯一特例 `45028` | `outcome: unknown`，exit 0 | **先查台账核实，绝不自动重试** |
| **结果已确定失败** | 能确定没做成。线索：**请求未发出**（鉴权 401/403、参数校验不过、连接未建立、缺凭据、5xx 带 `"sent": false`），**或**微信明确回了拒绝码 | `outcome: failed`，exit 1 | 改配置/参数再来；配置错误**绝不静默通过** |

具体错误码归桶：

| 码 | 含义 | 信封 | 处置 |
|---|---|---|---|
| `40164` | 调用 IP 不在白名单 | `failed` | 找管理员核对生产服务器出口 IP |
| `45009` | 接口调用频控 | `failed` | 等一等再试，别连续重跑 |
| `48001` | 接口未授权 | `failed` | 核对服务号认证与权限状态 |
| `53501` | 发布过于频繁 | `failed` | 隔开时间再发 |
| `45028` | 群发保护，需管理员手机 30 分钟内确认 | **`unknown`** | **不是失败**，通知管理员确认 |

**确定性 errcode 拒绝一律归 `failed`**（exit 1，透传 `wechat_errcode`/`wechat_errmsg`/`hint`）：微信明确说了
没做成，结果确定，**不查台账**——`unknown` 的意义是防「可能已生效」的误重试，确定拒绝没有这个风险。

**唯一例外 `45028`** → `outcome: unknown`（exit 0），它是真正的结果未确认。`hint` **固定为这句**：

> 群发保护已触发：请管理员在 30 分钟内于手机微信确认本次群发；超时未确认则本次失败。之后以台账/后台核实为准。注意：本次已计入本月群发配额（4 次），若管理员超时未确认（实际未发出），可请管理员删除对应群发流水校正配额

⛔ 不新增第五态：`done|partial|failed|unknown` 四态信封是全 skill 家族的共同约定，语义由 `hint` 承载。

### 定时队列撞上 45028：`unconfirmed` 终态

定时群发到点执行时撞 45028，队列这条任务落 **`unconfirmed`**（不是 `failed`），`fail_reason`
固定为「45028群发保护待管理员确认，配额流水已计」。

它既不能算 `done`（没确认就确实没发出去），也不能算 `failed`——**归 `failed` 会诱导运营照失败重排一条，
而管理员一确认就是真发出：两次推送 + 烧掉两次月配额，全都不可逆。**

看到这个状态只做两件事：**催管理员去手机微信确认**（30 分钟内，超时即本次未发出）；**绝不重排**。
若管理员确实超时没确认（实际没发出去），请管理员按「45028待管理员确认：」前缀捞流水删掉，把配额校正回来。
