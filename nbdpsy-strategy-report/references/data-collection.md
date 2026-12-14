# 六组经营数据的采集口径

## 只读访问与交付

按报告范围分组，可并行。只能使用管理员已授权的只读连接。生产业务库仅执行只读 `SELECT` 和表结构查询，禁止直写、导出明细、把密码写进命令或将凭据交给其他代理。查询失败要记录缺口，不等待未知任务、不补造数字。

按 `Asia/Shanghai` 取左闭右开的月度窗口。`appointments`、`payment_orders`、`users` 中按当地时间存储的无时区字段使用本地月界。带时区的列（如 `events.created_at`）显式指定 `+08:00`。先核对字段类型再套用。

各组交付本月值、环比与结构拆分，每个关键数字附数据源、字段、过滤条件和时间窗。只交付必要的汇总数据，区分无记录、未覆盖和真实零值。历史快照示例只供核对，不能直接当作本期事实。

## 第 1 路 · 预约与会话

采集：已发生会话总量（正式/预沟通分列）、会话小时数、活跃来访者、新来访首会数、按咨询师拆分、
新建预约（剔占位）、取消/爽约/改约、循环占位规模、待确认待付款积压、booking_queue 排队。

- **「已发生会话」= `status IN ('completed','pending_feedback')`**。pending_feedback 是自动完成待反馈态，
  占比约九成——只数 completed 会低估一个数量级。
- **占位行判据 = `is_placeholder = true`**。`series_key` 全表非空，**不可**用作占位判据。
  循环判据两口径不等价：会话口径用 `recurrence_interval_days > 0`，新建口径用 `origin='recurring'`
  （序列首场 origin='normal' 但 interval>0）。
- 取消统计必须剔占位，否则取消量虚报近一倍；取消有两个归月口径（cancelled_at=动作口径 /
  appointment_date=场次口径），报告用动作口径、注明即可。
- 积压（pending_confirm/pending_payment）是**查询时刻快照**不是月末快照；其中约七成多是占位序列的
  未来分期，「真实待付款」要剔占位后再算，否则欠款高估数倍。
- 预沟通 `session_count` 恒为 0，计费会话数只对正式咨询求和。
- 从所有口径剔除测试账号，按主仓库受控名单核对。
- 交付溯源很有价值：按「预约创建月」拆当月会话，能算出「本月交付有多少靠往月序列兑现」。

## 第 2 路 · 财务

先按 [KPI 定义](kpi-definitions.md) 核算当月应计咨询收入。收款和退款另表核对，列毛额/净收/订单数/客单价/付费用户/首付新客/退款结构/支付渠道/订单类型/按咨询师净额/
优惠券核销/平台分成/LLM 成本。

- 支付成功 = `payment_status IN ('paid','partial_refunded','refunded')` 且按 `paid_at` 归月；
  金额字段单位是**元**（先抽样验证再汇总）；用 `actual_amount`（`total_amount` 含未抵扣优惠差额）。
- 净收款按两种口径核对。订单批次口径 = 毛额 −「该批订单」退款；现金流口径 = 毛额 − 当月发生退款
  （`refunded_at` 归月，含跨月旧单退款）。两者差额单独列出。
- 咨询师关联**必须走 `apt_no`**（`payment_orders.appointment_id` 大量为 NULL，走它得 0 行）。
- 优惠券让利额取订单侧 `discount_amount`（`user_coupons.discount_value` 对 percentage 券存的是折扣数
  不是金额）；承担方拆分看 `coupon_templates.cost_bearing`。
- 平台分成：`counselor_income` 台账可能为空，此时只能按 `counselors.commission_ratio` 当前值反推，
  报告里必须注明是派生值。
- 退款原因值得文本归类：「小红书已付/站外支付」类是对账性退款，剔除后另报一个「真实退款率」。
- 循环预约的支付超时自动取消属于正常催付规则。按付款流失信号分析，连续发生时提示接待跟进。没有异常证据时不认定为产品故障。

## 第 3 路 · 增长转化

采集：新注册（按来源拆：小程序/网页手机号/邮箱/Google/后台补录）、leads 线索台账（渠道/加微/
预沟通/成交漏斗）、预沟通→正式当月转化、埋点渠道（PV/UV/新访客首触/转化事件）、脱落与回流。

- 官网月度 UV 用 events 明细 `COUNT(DISTINCT visitor_id)` 且**排除 `properties->>'origin'='server_synthetic'`**
  （服务端合成兜底事件）；daily_aggregates 的 uv 是逐日去重、跨月相加会重复计人。
- booking_complete 分两档：营销站真实事件 vs 服务端合成兜底（多来自小程序、无首触归因），必须分开报。
- 埋点上线日之后才有的事件（如 booking_step_view）不能与上月的 0 做环比，注明覆盖天数。
- leads 成交 = `is_closed = true`（NULL 与 false 均算未成交）；注意台账上线日，上线前的月份是回溯补录。
- 脱落检测的**首跑日会一次性清出历史积压**，「月度新增脱落」要看首跑日之后的记录。
- 内部流量已被 `nbdpsy_internal` cookie 在 SDK 层拦截不落库；表内 `channel='internal'` 指站内跳转，
  是另一回事。

## 第 4 路 · 小红书账号

按[运营查账流程](../../nbdpsy-xiaohongshu/references/07-运营.md)核对已授权的目标账号。使用同级兼容目录 `nbdpsy-xiaohongshu-creator/scripts/note_ops.py --ledger <账号> --limit 50 --offset 0` 读取台账。按页递增偏移量，核对同步时间，按笔记 ID 去重。`counts` 只统计当前页。

- **篇数只认 `--ledger` 台账口径**；表现指标来自创作中心导出，两者数量对不上是常态（老帖/私密/
  标题截断导致的差异，逐项注明）。
- 导出指标是**累计值**且时间窗混合（曝光/涨粉是 T-1、阅读/点赞是实时）——跨日对比必须用
  「两天都在导出表内的笔记」配对做差，账号级 total 直接相减会因笔记集合漂移得出假下降。
- 有上期诊断/报告的，逐条对照其结论：仍成立/有变化，用成熟样本（发布 ≥7 天）复算相关系数。
- 只读！不发布、不修改、不删除任何笔记。

## 第 5 路 · SEO / 博客 / 公众号

数据源：NBDpsy 仓库 `seo-geo/ops/logs/` 下 gsc-weekly.csv、bing-weekly.csv、ai-crawler-stats.csv、
index-sentinel.csv + 生产库 blog_posts / blog_comments / wechat_* 表。

- GSC 周报可能缺周（环比失真时按周均比较并注明）；平均排名按展现加权。
- Bing 的 `*_7d` 列是快照日往前 7 天滚动值，非自然月；查询词数取期末快照值不求和。
- AI 爬虫 CSV：`log_first_line_hint` 变更 = 日志轮转，其后首个快照是残窗、数据塌陷是假象——
  横向比较用单快照峰值；CSV 的 AI referrer 列与 events 实测可能矛盾，以 events 为准。
- blog_posts.view_count 是发布至今累计计数器，与 events 的 blog_post_view 是两套独立计数，不可混比。
- 博客评论要查用户分布——功能自测账号的批量评论不能当有机互动。
- 公众号未接入期间「无数据」是客观事实不是采集失败，报告写「未启动」而非 0。

## 第 6 路 · 战略基线提炼

查找同类型上期底稿、指标定义和覆盖本期的战略文档。历史示例包括 `docs/运营深度分析报告-2026H1.md` 与 `docs/战略规划-双主线-2026H2-2027.md`。列出主线、核心指标、基线、承诺的行动和本期需要回答的问题，标注出处与章节。站外事项缺证据时标待确认。

## 小红书互动归因

自 2026-07-31 起，创作中心的赞、藏、评可能含矩阵账号互动。核实快照采集时刻和自动互动上线时刻，分界日不确定时单独标注。

- 机制上线前，用 `note_metrics_daily` 的自然互动快照。
- 上线后，按同笔记、同时间窗对齐快照增量，再扣除 `note_interactions` 和 `browser_jobs` 中已完成的矩阵互动或评论。先去重，避免同一行为被扣两次。
- 手工互动可能没有记录。将外部互动标为估算，写清覆盖范围。不能分离时只报总量和限制，不以混合值论证自然增长。
