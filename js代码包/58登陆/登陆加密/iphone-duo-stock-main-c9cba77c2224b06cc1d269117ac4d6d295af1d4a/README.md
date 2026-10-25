# iPhone 全商圈到店库存采集器（iphone-duo-stock）

一条命令把 **Apple 官网 HK 全部 5 个商圈 × iphone-duo 全部 8 个 SKU = 40 条到店库存**
采全、写本地 CSV、推 Kafka（Topic `stock-report`）：

> ★ **2026-10-24 范围收敛**：只采 **HK**、只采 **iphone-duo**（CN 与 pro/pro-max 已下线，
> 但代码与配置全部保留，改 `.env` 两行即可开回来，见 §1 的「范围开关」）。

```bash
uv run iphone-duo-stock --strict -v
```

本项目的采集内核移植自参考实现 `../apple-go-buy-crawler/list_正式.py` 的**反封控措施**
（Cookie 票池 + 铸票进程 + 秒拨 IP 代理池 + 黄金请求形态 + 541 多票对账），
但重写成标准的爬虫框架：配置、引擎、模型、落库、消息契约、调度分层解耦，可单测、可常驻。

- **不需要登录账号**：整个链路只用 Apple 匿名接口，被风控（541/500/拦截页）就直接换票、换出口 IP，
  不做无谓退避 —— 票和 IP 都是可再生资源，数据完整性优先。
- **不依赖浏览器**：`curl_cffi` 直接复刻 iOS 真机 TLS/JA3 指纹 + Shield Cookie，没有 Playwright/Chromium。
- **静默丢数据一律可见化**：批次不全、概要缺失、写保护都会在结果 JSON 与日志里显式暴露，
  绝不把「没查到」写成「无货」。

---

## 1. 数据口径（以参考实现 `list_正式.py` 为准）

| 项 | 当前值（`.env`） | 全量口径（改回开关即可） |
| --- | --- | --- |
| 地区 | **HK** | CN + HK |
| 商圈（`queryAddress`） | **5**（HK 5 个区域锚点） | 46 = CN 41 + HK 5 |
| SKU | **8** / 地区（HK `*ZA/A`） | 40 / 地区（CN `*CH/A`、HK `*ZA/A`，已剔除 AppleCare 服务计划 part） |
| item | **40** = 5 × 8（每 item = 一个商圈 × 一个 SKU） | 1840 = 46 × 40 |
| 覆盖门店 | **HK 6 家**（`config.HK_DUO_STORES`） | CN 48 家 + HK 6 家（商圈数 ≠ 门店数：一个商圈返回周边多家门店） |
| 目标系列 | `iphone-duo` | `iphone-duo`、`iphone-18-pro`、`iphone-18-pro-max` |

### 范围开关（两处，必须成对改）

| `.env` | 当前 | 作用 |
| --- | --- | --- |
| `TARGET_REGIONS` | `HK` | 本轮采哪些地区；取值是 `config.REGIONS` 的键子集（`CN` / `HK` / `CN,HK`）。拼错或留空会**回落到全量**，绝不静默变成「0 个地区」而产出一个空的成功 run。 |
| `TARGET_SERIES` | `iphone-duo` | 本轮采哪些机型（逗号分隔）。 |
| `COOKIE_MINTER_STOREFRONT_MIX` | `HK=1.0` | 铸票门店配比，**必须与 `TARGET_REGIONS` 对齐**。只采 HK 却按 `CN=0.85` 铸票，等于 85% 算力铸成用不上的 CN 票，HK 票池长期饥饿。 |

收窄地区时 `CollectorEngine.start()` 会做两件配套动作，避免「配置改了、票池没跟上」：

1. **先杀上一轮遗留的 minter，再清票**（顺序不能反：旧 minter 还在按旧配比铸票，
   反过来会让它在窗口期把范围外的票写回池子）。清票 = 删掉 `.cookie_pool/active` 里
   `storefront` 不在 `TARGET_REGIONS` 内的票文件。**为什么必须清**：票池是跨 run 复用的磁盘目录，
   几十张 CN 票会把水位撑满 → minter 认为「池子满了」不补 HK 票；同时撑过预热门槛
   `CRAWLER_MINTER_WARMUP_MIN_TICKETS` → 阻塞预热被跳过，而热路径
   `acquire(storefront="HK")` 一张 HK 票都拿不到 → HK 全程 541/无票。
2. **CN 整段跳过**（连 `RegionCollector` 都不建），否则会产出一个 0 锚点的空 collection，
   把 `plannedLocations` / `regionRounds` / `writeProtected` 全染上一个假地区。

**代理校验口径跟着 `TARGET_REGIONS` 走**（两处，都不会拿 CN 口径去打 HK 接口）：

- 深度校验的黄金探针已按地区字典化 —— `GOLDEN_PROBES = {"CN": GOLDEN_CN_PROBE_*, "HK": GOLDEN_HK_PROBE_*}`
  （HK = 料号 `MK2D4ZA/A` + 商圈 `中環` + referer `hk-zh/shop/buy-iphone/iphone-duo`）。
  `install_proxy_validator()` 取本轮 `TARGET_REGIONS` 里第一个配了探针的地区；若一个都没配，
  则退回 favicon 浅校验并打日志说明。
- 浅校验域名 `VALIDATE_URL` 同样自动切换：`TARGET_REGIONS` 不含 CN 时用
  `https://www.apple.com/favicon.ico`，含 CN 时用 `https://www.apple.com.cn/favicon.ico`
  （exp3 实测 50 个同批秒拨 IP：`.com` 通 38/50 > `.com.cn` 通 33/50，且有 2 个 IP **只通 cn 不通 com**；
  HK 打的是 `www.apple.com` 国际边缘，用 `.com.cn` 做闸门会放进一批「国内 CDN 能通、国际站不通」的 IP）。
  显式配了 `PROXY_VALIDATE_URL` 则完全尊重配置。

> 注意 `validate_raw()` 用 `opener.open()` **不读 body**，拿到响应头就返回 —— 所以浅校验量的是
> **TTFB（首字节可达性）而不是吞吐**，别指望它能筛掉「连得上但下载慢」的 IP。`PROXY_SHALLOW_TIMEOUT`
> 收紧到 6s 的作用是挡掉连 TTFB 都拖的烂 IP（通过率仍有 21~44/50）。慢 IP 半途截断由热路径换 IP +
> 阶段2 波次重提兜底。
>
> 当前 `.env` 里 `CRAWLER_PROXY_DEEP_VALIDATE=0`：深校验**不安装**，补拉只走 favicon 浅校验。
> 原因是 exp5 实测白天深校验（探针 parts=1，28,829B / 5.7~15s）只能过 38%，还吃掉 ~20s IP 寿命，
> 入池速率 0.24 IP/s 追不上消耗；HK-only 每轮只有 5 个请求，坏 IP 交给重提兜底更划算。夜间 IP 质量高时可置 1 恢复。

- CN 商圈是 `省 市 区` 三段字符串（直辖市必须写 `上海 上海 浦东新区`，少一段 Apple 地理编码失败、返回 0 家门店）；
  HK 商圈是区域名（`中環/銅鑼灣/九龍塘/尖沙咀/沙田`），查询串为 `"香港 " + 区域`。
- `iphone-18-pro-max` **没有独立购买页**（实测 404），它的 SKU 挂在 `iphone-18-pro` 页里；
  发现阶段按购买页 slug 去重折叠（`SERIES_PAGE_SLUG`），`series` 字段仍取 Apple 概要原值，
  因此 Pro Max 的 `series` 恒为 `iphone-18-pro`，靠 `screen=6_9inch` 区分（与参考实现一致）。
- CN 的 `陕西 西安 碑林区`、`广西 南宁 青秀区`、`贵州 贵阳 南明区` 当地无直营店，
  Apple 恒返回 0 家门店 —— 这是**合法空结果**，照常落库、照常推 Kafka、照常计入覆盖率。
- 库存判定：`partsAvailability[SKU].pickupDisplay == "available"`；兼容旧业务规则
  `pickupDisplay == "unavailable"` 且 `messageTypes.regular.storeSelectionEnabled == true` 也算可购。

接口：

| 用途 | CN | HK |
| --- | --- | --- |
| 购买入口页 | `https://www.apple.com.cn/shop/buy-iphone` | `https://www.apple.com/hk-zh/shop/buy-iphone` |
| SKU 概要（阶段1） | `/shop/updateSummary` | `/hk-zh/shop/updateSummary` |
| 到店库存（阶段2） | `/shop/fulfillment-messages` | `/hk-zh/shop/fulfillment-messages` |

---

## 2. 架构

```text
src/iphone_duo_stock/
  cli.py            命令行入口（参数 → Settings 覆盖 → run / run_scheduler）
  config.py         .env 加载、地区与商圈目录（REGIONS 全量）、TARGET_REGIONS 开关、Settings
  runner.py         单轮编排：CN→HK 顺序采集、指标汇总、CSV 落库、Kafka 推送、飞书播报
  models.py         PairFetch / RegionCollection / RunSummary（含覆盖率与写保护语义）
  parsing.py        文本归一化工具（消息契约兜底推断用）
  report.py         Kafka `stock-report` 消息契约构造（逐字节对齐参考实现）
  repository.py     本地 CSV 读写（crawl_runs / stock_snapshots / location_runs / request_metrics）
  kafka.py          MqProducer 生命周期与投递降级
  feishu.py         巡检播报
  engine/
    collector.py    ★ CollectorEngine（票池/代理池/黄金形态/541 归因/safe_request）
                      + RegionCollector（发现 → 阶段1 → 阶段2 → 合成 → 写保护）
    cookie_pool.py  Cookie 票池（.cookie_pool/active 文件票，扫描/剔除/等待）
    cookie_minter.py 铸票常驻进程（可独立 `python -m iphone_duo_stock.engine.cookie_minter`）
    shield_mint.py  Akamai Shield 铸票（CN/HK storefront 画像、ua_class）
    proxy_pool.py   秒拨 IP 代理池（juliang 主 / ip-pool 兜底，TTL、在途闸门、冷却、深度校验）
scripts/
  verify_run.py     独立核验一轮采集（CSV 记录 vs 参考实现线上产出，只读，见 §10）
tests/              49 个单测（配置、契约、飞书、解析规则、runner 汇总语义、
                    verify_run 的方向性判定：只有「参考有我们没有」才算丢数据）
```

单轮数据流：

```text
engine.start()：票池扫描 → 杀遗留 minter + 清范围外票 → 拉起新 minter → 等首票 → 代理池预热（黄金探针深度校验）
  ↓
CN（顺序，绝不与 HK 并发：地区级打点是 stats 前后差分）
  discover_tasks()      购买入口页 → 机型页 → 40 SKU（剔 AppleCare），30 分钟缓存，只缓存非空
  阶段1 updateSummary   40 SKU 的标题/颜色/容量/屏幕/主图/在售，30 分钟缓存，后台守护线程刷新
  阶段2 fulfillment-messages  41 商圈 × 2 批（每批 ≤20 SKU）= 82 个 (商圈,批) 任务，分波并发、失败整波重提
  合成 items            按 batch_index 归并门店，键序 = SKU 原序；批次不全 → partialLocations
  ↓
HK 同上（5 商圈 × 2 批 = 10 任务，票必须 ua_class="s"）
  ↓
CSV 批量写（写保护地区整段跳过）→ Kafka 每 item 一条 envelope（key=partNumber）→ 飞书播报
```

---

## 3. 反封控内核（移植自 `list_正式.py` 的实测结论）

1. **票池 + 铸票进程**：`.cookie_pool/active` 里的文件票（Shield `shld_bt_m`/`shld_bt_ck` + impersonate 画像 +
   risk_score）。minter 常驻补票，`COOKIE_MINTER_STOREFRONT_MIX=CN=0.85,HK=0.15`；
   **HK 只能用 `ua_class="s"`（Safari 系）票** —— 桌面 Chrome 票在 `apple.com` 国际站恒 541
   （实测 ua=c 直连 0/7、代理 0/14；ua=s 直连 7/7）。**minter 生命周期跟随本次 run**：
   `engine.start()` 先杀掉上一轮遗留的 minter、再用当前 env 拉一个新的，`engine.stop()` 收掉它
   （SIGTERM → 最多等 12s → SIGKILL），不留孤儿继续烧代理 IP。
2. **每次请求都取新鲜票 + 新鲜出口**：`safe_request` 每请求构 session（缓存键含 `base_url` 与 proxy：
   cookie 域按 `path_prefix` 区分 `.apple.com` / `.apple.com.cn`，跨地区复用旧 session 会一个 cookie 都发不出去 → 恒 541）。
3. **541 归因二分（关键）**：
   - 同一张票只在 **1 个出口** 上 541 → 判「出口被 Shield 拒」：冷却该 IP、**保留票**、换出口重试；
   - 同一张票在 **≥2 个不同出口** 都 541 → 判「票不合格」：`evict` + **零延迟**换票；
   - 直连侧没有多出口可对账，改用**多票对账**：60s 窗口内 ≥3 张不同票直连 541 → 判本机出口 IP 级封控
     （实测本机直连约 180 请求后跨票跨域全 541 且不自愈），**一张票都不 evict**，静默直连
     `CRAWLER_DIRECT_BLOCK_COOLDOWN` 秒并强制走代理池；代理侧同样有「≥2 出口 541」的系统性风暴对账。
4. **该走代理却拿不到 IP 时绝不退回直连**：催一次补拉 + 短睡空等（最多 `CRAWLER_PROXY_WAIT_MAX` 次），
   仍无 IP 才抛 `RateLimitedError` 交给波次重提；空等**不计入** attempt。
   （旧逻辑退回直连会烧掉本机出口配额，且「541 + 无出口」无法与「票不合格」区分，曾连锁淘汰 134 张好票。）
5. **其它状态**：`500` 只换票不冷却出口；`407/460/curl 7|35` 冷却并在本次重试里 `exclude` 该 IP；
   `curl 56` / `curl 28 with N out of M bytes`（秒拨 IP 到期，66~69s 死亡悬崖）只短避让不摘除。
6. **秒拨 IP 代理池**：juliang 主供应商（`pt=1` 只有 ~60s 存活，`PROXY_IP_TTL=50` 强制到期换 IP）+
   ip-pool 兜底；`PROXY_MAX_INFLIGHT_PER_IP=2` 在途闸门；入池前用**黄金探针**（真票 + 真业务接口单 SKU）
   深度校验，favicon 能通 ≠ 业务接口能通。
7. **`PICKUP_BATCH_SIZE=20` 是正确性硬上限，不是风控上限**：Apple 只回答 `parts.0..parts.19`，
   超出部分**不报错、不 541，直接静默丢弃** → 40 SKU 必须拆 2 批，再按 `storeNumber` 归并。
8. **黄金请求形态**：`fae=true&pl=true&mts.0=regular&mts.1=compact` + iOS 真机 Reqable 抓包的
   `accept` / `accept-language` / `sec-fetch-*` / `priority: u=3, i` / `referer`，
   已删掉 `src=apd`、`x-requested-with` 等本地多余指纹。
9. **拿不到响应必须抛异常**：`fetch_pickup_batch` / `fetch_sku_detail` 失败一律抛 `RateLimitedError`，
   绝不返回「结构完整的空字典」—— 那正是参考实现踩过的「静默丢批盲区」（实测一轮丢 20 批且计数恒 0）。

---

## 4. 安装

要求 Python 3.12+（实测 3.14）。依赖 `curl_cffi`、`requests`、
`company-mq-sdk`（Kafka）、`ip-pool-sdk`（代理兜底），后两者走 SSH 私有源。

```bash
cd iphone-duo-stock
uv sync --extra dev
cp .env.example .env      # 填 CSV_DATA_DIR / Kafka / JULIANG_API_URL（或 IP_POOL_*）
```

`.env` 已被 Git 忽略；`Settings.from_env()` 只做 `setdefault`，**已导出的环境变量优先于 `.env`**。

---

## 5. 运行

```bash
# 完整一轮：TARGET_REGIONS 内全部商圈全采 + CSV + Kafka + 飞书，未全覆盖或超预算则退出码 2
uv run iphone-duo-stock --strict -v

# 常驻：每 180s 一轮，跑 10 轮（上一轮超节拍则立即续跑）
uv run iphone-duo-stock --interval 180 --max-cycles 10

# 只采集不落库（连通性验证）
uv run iphone-duo-stock --location-limit 2 --budget 180 --no-csv --no-kafka --no-feishu -v

# 另存结果 JSON（stdout 仍会打印；日志走 stderr）
uv run iphone-duo-stock --output artifacts/run.json
```

| 参数 | 说明 | 默认（env） |
| --- | --- | --- |
| `--budget` | 单轮**软**预算秒数；阶段2 重提可在 `--grace-seconds` 内继续 | `BUDGET_SECONDS=600` |
| `--max-workers` | 共享线程池并发（CN/HK 顺序复用） | `CRAWLER_MAX_WORKERS=64` |
| `--grace-seconds` | 硬截止宽限：软预算到点后仍可重提的上限 | `CRAWLER_HARD_DEADLINE_GRACE=900` |
| `--location-limit` | 每地区只采前 N 个商圈（调试）；0/负数 = 全部 | `LOCATION_LIMIT=0` |
| `--no-proxy-pool` | 关闭代理池全程直连（**预期 541**，仅对照实验） | `CRAWLER_USE_PROXY_POOL=1` |
| `--no-minter` | 不自动拉起铸票进程（需自行保证票池有票） | `CRAWLER_AUTO_START_MINTER=1` |
| `--no-csv` / `--no-kafka` / `--no-feishu` | 分别关闭三个下游 | — |
| `--dry-run` | 不写 CSV / 不连 Kafka producer | — |
| `--strict` | `usableCoverageRate != 1.0` 或超预算 → 退出码 2 | — |
| `--interval` / `--max-cycles` | 常驻调度间隔与轮数（0 = 一直跑） | — |
| `--output` | 额外把结果 JSON 写文件 | — |
| `-v` | DEBUG 日志 | — |

单独运维铸票进程（一般不需要，`engine.start()` 会自动拉起）：

```bash
uv run python -m iphone_duo_stock.engine.cookie_minter --once --target 24 \
  --concurrency 6 --storefront-mix CN=0.85,HK=0.15
tail -f .cookie_pool/minter.log
```

★ **停主进程用 `kill -TERM <pid>` 或 Ctrl+C，别用 `kill -9`**：`cli.main` 把 SIGTERM 转成
`KeyboardInterrupt`，复用 Ctrl+C 那条收尾链路（`runner` 的 `finally → engine.stop → _shutdown_minter`），
minter 会被同步收掉；退出码 SIGTERM=143 / SIGINT=130。收尾万一卡住（上限 12s），
**再发一次 SIGTERM** 就走默认动作立刻强杀。
`kill -9` 主进程则不会连带杀 minter —— 它是 `start_new_session=True` 起的独立会话子进程，
会变孤儿继续铸票、继续烧代理 IP，且心跳一路健康（`--stats` 仍显示 `alive=True`），
从票池视角完全看不出主进程已经没了，只能等下一次 run 启动时的 `_kill_stale_minters()` 延迟清扫。

---

## 6. 关键环境变量

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `CSV_DATA_DIR` | `data`（相对路径按项目根解析） | 本地 CSV 落库目录，四张表就是该目录下四个同名 `.csv` |
| `KAFKA_BOOTSTRAP_SERVERS` / `KAFKA_TOPIC` / `KAFKA_TTL_SECONDS` | — / `stock-report` / `180` | 未配置则只写 CSV，不报错（记 `kafkaError`） |
| `KAFKA_SECURITY_PROTOCOL` | 自适应 | 用户名密码都非空 → SASL_PLAINTEXT，否则 PLAINTEXT |
| `FEISHU_WEBHOOK_URL` | 空 | 空则不播报 |
| `TARGET_REGIONS` | 代码默认 `CN,HK`；本仓库 `.env` 写死 `HK` | 本轮采哪些地区；收窄时自动清范围外存量票（见 §1） |
| `TARGET_SERIES` | `iphone-duo,iphone-18-pro,iphone-18-pro-max` | 逗号分隔；pro-max 自动折叠到 pro 页 |
| `BUDGET_SECONDS` / `CRAWLER_HARD_DEADLINE_GRACE` | `600` / `900` | 软预算与硬截止宽限 |
| `CRAWLER_MAX_WORKERS` | `64` | 线程池并发 |
| `PICKUP_BATCH_SIZE` | `20` | **不要调大**（Apple 只回答前 20 个 `parts.N`） |
| `CRAWLER_REQUEST_TIMEOUT` | `15` | 阶段2 大响应（150~330KB 不压缩）超时 |
| `CRAWLER_SKU_CACHE_TTL` / `CRAWLER_SUMMARY_CACHE_TTL` | `1800` | SKU 列表与概要缓存（变化以周为单位） |
| `CRAWLER_PHASE1_MAX_ROUNDS` / `CRAWLER_PHASE2_MAX_ROUNDS` | `4` / `8` | 波次重提上限 |
| `CRAWLER_DIRECT_BLOCK_COOLDOWN` / `CRAWLER_PROXY_STORM_COOLDOWN` | `300` / `60` | 541 归因静默期 |
| `COOKIE_POOL_DIR` / `COOKIE_POOL_HEARTBEAT` | `.cookie_pool/active` / `.cookie_pool/minter.heartbeat` | 票池介质 |
| `COOKIE_POOL_TARGET` / `COOKIE_POOL_MIN` | `24` / `4` | 票池水位 |
| `COOKIE_MINT_CONCURRENCY` / `COOKIE_MODE` | `6` / `full` | 铸票并发与画像模式 |
| `COOKIE_MINTER_STOREFRONT_MIX` | `CN=0.85,HK=0.15`；只采 HK 时改成 `HK=1.0` | 票画像门店配比，**跟着 `TARGET_REGIONS` 改**（HK 必须 Safari 系 `ua_class=s`） |
| `CRAWLER_MINTER_WARMUP_MIN_TICKETS` / `_TIMEOUT` | `4` / `300` | 冷启动阻塞铸票预热 |
| `JULIANG_API_URL` / `IP_POOL_TOKEN`+`IP_POOL_KEY`+`IP_POOL_URL` / `PROXY_PROVIDER` | — / — / `juliang` | 代理来源；ip-pool 三项齐全才启用兜底 |
| `PROXY_IP_TTL` / `PROXY_MAX_INFLIGHT_PER_IP` | `50` / `2` | 秒拨 IP 存活期与在途闸门 |
| `PROXY_POOL_MAX` / `PROXY_SPARE_TARGET` / `PROXY_SPARE_LOW` | `96` / `36` / `30` | 池容量水位；**不要设 TARGET < LOW** |

> ⚠ 本项目与 `../apple-go-buy-crawler` 各用**独立票池**（各自的 `.cookie_pool/`），互不干扰；
> 参考项目的 minter 在宿主机常驻，不要在本项目里去动它。

---

## 7. 本地 CSV 落库（`CSV_DATA_DIR`，默认 `data/`）

所有时间字段（`startedAt` / `finishedAt` / `collectedAt`）写的是**上海本地时间的 naive 值**：
CSV 单元格不带时区，`2026-10-24 00:19:55` 就是北京时间 00:19:55（外部按 UTC 解析需自行 −8h）。
Kafka envelope 的 `collectTime` / `reportTime` 则是带 `+08:00` 的 ISO 字符串；
这两个值也随轮次写进 `crawl_runs.csv`，因此**只凭 CSV 就能精确重放本轮推送给 Kafka 的内容**
（`scripts/verify_run.py` 就是这么做的）。

| 文件 | 粒度 / 唯一键（写入时按此去重） | 内容 |
| --- | --- | --- |
| `crawl_runs.csv` | `runId` | 每轮总览：覆盖率、`summaryCoverage`、`partialLocations`、`missingSummarySkus`、写保护、延迟分位、状态分布、`engineStats`、Kafka/CSV/飞书结果、`collectTime`/`reportTime`、`stockPreview` |
| `stock_snapshots.csv` | `runId + region + queryAddress + partNumber` | **满轮条数 = Σ(地区锚点数 × 该地区 SKU 数)**（当前 HK-only = **40 条**；历史 CN+HK 全机型 = 1840 条）：`available`、`availableStoreCount`、`storeCount`、`stores[]`、`title`/`color`/`storage`/`screen`/`imgUrl`/`onSale`、`collectedAt` |
| `location_runs.csv` | `runId + region + location` | 每商圈：批次数、完成批次、门店数、是否完整、耗时、错误 |
| `request_metrics.csv` | 纯追加（不去重） | 每次 (地区,商圈,批) 请求：状态码、耗时、出口 IP、尝试次数 |

存储实现（`repository.py::CsvRepository`）：

- `crawl_runs.csv` 走「读全表 → 按 `runId` 合并 → 原子重写（`*.csv.tmp` + `os.replace`）」，等价于原来的 upsert；
  其余三张表是批内按唯一键去重后**纯追加**（`runId` 含 uuid，天然不会跨轮撞键）。
- 容器类型（`stores[]` / `summaryCoverage` / `engineStats` / `statusCounts` 等）用紧凑 JSON 存进一格，
  读回时按 JSON 字面量白名单还原成 dict/list/bool/int/float；`None` 与空串都写空串（**读回不可区分**）。
- 表头只向后扩列、不重排历史列；文件落后时整表重写一次。新建用 `utf-8-sig`（Excel 直接可读中文）、
  追加用 `utf-8`（避免文件中间插 BOM）、读取统一 `utf-8-sig`。写方法全程持锁（`asyncio.to_thread` 并发调用）。

```bash
uv run python scripts/verify_run.py                                # 取最新 runId 全量核验
uv run python scripts/verify_run.py --run-id 20261024T164659-3a07a66e
```

**写保护**：某地区「商圈失败 >50%」或「概要覆盖 <30%」或「合成 0 items」→ 该地区本轮
`writeProtected=true`，CSV 与 Kafka **整段跳过**，保留上轮完整数据，绝不写残缺。

---

## 8. Kafka 消息契约（Topic `stock-report`）

与参考实现 `push_items_to_kafka` **完全一致**：**每个 item 一条 envelope，key = `partNumber`**
（同一 SKU 落同一分区、顺序消费）。满轮消息数 = `itemCount`（当前 HK-only = **40 条**；历史 CN+HK 全机型 = 1840 条）。

```json
{
  "dataSource": "apple-official",
  "collectTime": "2026-10-24T00:19:55+08:00",
  "reportTime": "2026-10-24T00:20:23+08:00",
  "ttlSeconds": 180,
  "items": [
    {
      "series": "iphone-18-pro",
      "partNumber": "MJT74CH/A",
      "title": "iPhone 18 Pro 256GB 黑色",
      "screen": "6_3inch",
      "color": "black",
      "storage": "256gb",
      "imgUrl": "`https://store.storeimages.cdn-apple.com/1/as-images.apple.com/is/iphone-18-pro-finish-select-black-202609?wid=2048&hei=2048&fmt=jpeg&qlt=90`",
      "onSale": true,
      "queryAddress": "浙江 杭州 拱墅区",
      "stores": [
        {
          "storeNo": "R471",
          "storeName": "西湖",
          "address": "杭州市西湖区延安路 98 号",
          "supplyStatus": "available",
          "pickupTip": "今天；Apple 西湖",
          "businessHours": "周一-周日: 10:00 - 22:00",
          "phone": "400-666-8800"
        }
      ]
    }
  ]
}
```

字段口径：

- `series` / `color` / `storage` / `screen` / `imgUrl` **一律取 Apple `updateSummary` 原值**
  （`dimensionColor`/`dimensionCapacity`/`dimensionScreensize` 本身就是 slug），只在缺失时用标题兜底推断；
  `series` **绝不按标题重推**（Pro Max 的 SKU 挂在 pro 页，标题重推会与参考实现不一致）。
- `color` 归一化到 `black` / `glacier` / `burgundy` / `silver` / `starwhite` / `nightsky`；
  `storage` 全小写（`256gb`/`512gb`/`1tb`/`2tb`）；`screen`：Pro Max `6_9inch`、Pro `6_3inch`、Duo `null`。
- `imgUrl` 的值**用反引号包裹**（`` `https://...` ``，与参考实现逐字节一致）。只在契约边界
  `report.wrap_img_url()` 包一次：CSV `stock_snapshots.imgUrl` 与引擎内部始终存裸 URL。
- `businessHours` = `{storeDays}: {storeTimings}`，多段用 `" | "` 连接，例如
  `周五-周六: 10:00 - 22:30 | 周一-周四, 周日: 10:00 - 22:00`；只有半边时不留孤冒号。
- `stores[]` 只保留 7 个字段：`storeNo`/`storeName`/`address`/`supplyStatus`/`pickupTip`/`businessHours`/`phone`；
  `supplyStatus ∈ {available, unavailable, ...}`，`stores` 为空表示该商圈无直营店（合法事实）。
- `title` / `storeName` / `address` 保留 Apple 原始写法（HK 含不换行空格 `\xa0`、店名可能带尾空格），不做 strip。
- 双写互不阻断：Kafka producer 创建/投递/flush 失败只记 `kafkaError` 并降级，不影响采集与 CSV；反之亦然。

---

## 9. 结果 JSON 字段

CLI 把汇总 JSON 打到 stdout，日志打到 stderr。重点字段：

| 字段 | 含义 |
| --- | --- |
| `runId` / `round` | 本轮标识 / 轮次序号（单次运行为 0） |
| `plannedLocations` / `completeLocations` / `usableCoverageRate` | 计划商圈 / 完整商圈 / 可用覆盖率（**满轮 = 1.0**；当前 HK-only 范围 **5/5**，历史 CN+HK 全量 46/46） |
| `coverageRate` | 同 `usableCoverageRate`（严格口径已统一：概要齐全 **且** 全部批次成功） |
| `skuCounts` | 每地区发现的 SKU 数（当前 HK-only = `{'HK': 8}`；历史全机型全量 40/40） |
| `summaryCoverage` / `missingSummarySkus` | 阶段1 概要覆盖率 / 未取到概要的 SKU（这些 SKU 会从该地区**所有商圈**消失 → 真丢数据） |
| `partialLocations` | 批次不全的商圈（≥1 批成功但 < 全部批 → stores 有静默缺口，已从 `completeLocations` 剔除） |
| `itemCount` / `stockDocumentCount` / `availableItems` | 合成 items / CSV 库存记录数 / 有货门店项数（当前 HK-only 满轮 **40/40**；历史 CN+HK 全量 1840/1840） |
| `kafkaPushed` / `kafkaMessageCount` / `kafkaSentCount` / `kafkaPushMs` / `kafkaTopic` / `kafkaError` | Kafka 结果（当前 HK-only 满轮 **40/40**；历史 CN+HK 全量 1840/1840） |
| `collectTime` / `reportTime` | 本轮 Kafka envelope 的两个时间戳（带 `+08:00`）；**同时落进 `crawl_runs.csv`**，因此仅凭 CSV 就能精确重放本轮推送的字节 |
| `csvWritten` / `csvWriteMs` | CSV 落库结果 |
| `feishuPushed` / `feishuError` | 飞书播报结果 |
| `requestCount` / `statusCounts` / `responseKinds` / `latencyMs` / `slowestLocations` | (商圈,批) 粒度的请求指标；`541/403/429` 即封控信号 |
| `banCount` / `banRate` / `challengeCount` | 风控统计（健康轮应为 0） |
| `engineStats` | 引擎打点：`requests`/`ok200`/`s541`/`s541_proxy`/`s500`/`other`/`ticket_swaps`/`evicted`/`no_ticket`/`no_proxy` |
| `regionElapsedMs` / `regionRounds` / `writeProtected` / `writeProtectReasons` | 地区级耗时、波次、写保护 |
| `crawlElapsedMs` / `totalElapsedMs` / `crawlWithinBudget` / `totalWithinBudget` | 采集耗时（落库前）/ 总耗时 / 两个预算口径 |
| `errors` | 本轮错误列表（截断 50 条） |

---

## 10. 已验证的完整实盘

### 10.1 当前范围（HK-only × iphone-duo）—— 连续 3 轮满覆盖，最新 2026-10-24 16:49:13

```bash
uv run iphone-duo-stock --strict --output artifacts/hk-run4.json   # → 退出码 0
uv run python scripts/verify_run.py --run-id 20261024T164659-3a07a66e
```

三轮**连续 PASS**，且逐轮变好（run4 为冷启动：启动前无任何 minter 进程，由 `collector.start()` 自动拉起）：

| run | 采集耗时 | 轮次 | coverage | items | Kafka | CSV | 请求数 | ok200 | 其它失败 | 541 | no_proxy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `hk-run2` 16:25 | 306s | 2 | 1.0 | 40 | 40/40 | ✅ | 35 | 13 | 16 | 6 | 3 |
| `hk-run3` 16:36 | 227s | 2 | 1.0 | 40 | 40/40 | ✅ | 27 | 13 | 12 | 2 | 0 |
| `hk-run4` 16:46 | **133s** | **1** | 1.0 | 40 | 40/40 | ✅ | **16** | 13 | **3** | **0** | **0** |

`verify_run.py` 对 run4 的判定（全部硬指标通过）：

```text
[csv ] crawl_runs=OK stock_snapshots=40(应40) location_runs=5(应5) request_metrics=5(应5)
[csv ] complete=5/5 itemCount=40 kafkaSent=40/40 kafkaPushed=True csvWritten=True
        summaryCoverage={'HK': 1.0} statusCounts={'200': 5} coverage=1.0
        partialLocations={} missingSummarySkus={}
[cov ] HK 锚点 应=5 实=5 缺=无 多=无 非200/未完成=无
[cov ] HK SKU=8(应8) 每锚点条数={8: 5}
[cov ] HK 门店 应=6 实到=6 缺=无 清单外=0
[kafka] envelopes=40 items=40 key==partNumber:True  契约字段不一致=0
RESULT: PASS ✅
```

> `verify_run.py` 那条 `WARN: HK 参考实现有、我们没有的 (SKU,门店) 162 个`（例如 `MJRP4ZA/A`）
> 是**预期告警、不判失败**：参考实现 `list_正式.py` 跑全机型，本项目当前范围只有 `iphone-duo`。
> 「有没有拿全」由门店覆盖那条硬指标判定（HK 6 家门店全覆盖）。

单测：`uv run pytest -q` → **89 passed**。

### 10.2 历史全量范围（CN+HK × 全机型，连续 4 轮满覆盖，最新 2026-10-24 01:09:52）

```bash
uv run iphone-duo-stock --strict -v --output artifacts/final-run3.json   # → 退出码 0
```

```text
runId                  20261024T010952-29e2cc49
collectTime/reportTime 2026-10-24T01:09:52+08:00 / 01:10:27+08:00（随轮次落库 → 可精确重放）
plannedLocations       46      completeLocations 46     usableCoverageRate 1.0
skuCounts              CN 40 / HK 40                   summaryCoverage 1.0 / 1.0
missingSummarySkus     {}      partialLocations {}      writeProtected CN/HK false
itemCount              1840    stockDocumentCount 1840  availableItems 7553
kafkaSentCount         1840/1840（topic stock-report，key=partNumber）  kafkaPushed true  316.2ms
csvWritten             true    csvWriteMs 365.67        feishuPushed true
requestCount           92      statusCounts {200: 92}   banCount 0  s541 0  challengeCount 0
engineStats            requests 180 / ok200 172 / s541 0 / evicted 0 / ticket_swaps 0 / no_proxy 1
crawlElapsedMs         34575（CN 25928 + HK 8644）       totalElapsedMs 35652（预算 600s）
latencyMs              avg 3800 / p50 2940 / p95 7734 / max 23912
errors                 []
```

`no_proxy 1` = 代理池某一瞬间取不到出口 IP。按「**绝不退回直连**」的原则空等一轮 + 触发补拉，
拿到 IP 后重试成功（所以 `statusCounts` 仍全 200、覆盖率仍 1.0）；只有连续空等超过
`PROXY_WAIT_MAX` 次才抛 `RateLimitedError`。

**独立核验**（`scripts/verify_run.py`：直读本地 CSV 取本轮记录，与参考实现 `list_正式.py`
的线上产出 `iphone_cn/hk_specs_with_pickup.json` 逐条比对）：

```text
[csv ] crawl_runs=OK stock_snapshots=1840 location_runs=46 request_metrics=92
[csv ] complete=46/46 itemCount=1840 kafkaSent=1840/1840 kafkaPushed=True csvWritten=True
        summaryCoverage={'CN': 1.0, 'HK': 1.0} partialLocations={} missingSummarySkus={}
[cmp ] CN ours=1640 ref=1640 only_ours=0 only_ref=0
       门店集合：我们缺=0 我们多=0 | supplyStatus不一致=0 契约字段不一致=0 标题不一致=0
[cmp ] HK ours=200  ref=200  only_ours=0 only_ref=0
       门店集合：我们缺=0 我们多=0 | supplyStatus不一致=1 契约字段不一致=0 标题不一致=0
[kafka] envelopes=1840 items=1840 key==partNumber:True
        envelope_keys=[dataSource, collectTime, reportTime, ttlSeconds, items]
        item_keys=[series, partNumber, title, screen, color, storage, imgUrl, onSale, queryAddress, stores]
        collectTime/reportTime 可从 crawl_runs.csv 精确重放:True
        与参考实现契约字段不一致条数=0
RESULT: PASS ✅
```

此前 00:19:55（`artifacts/full-run-46.*`）、00:37:54（`artifacts/final-run.*`）、
00:59:18（`artifacts/final-run2.json`）三轮同样是 46/46、1840/1840、`banCount 0`、退出码 0 ——
即**连续四轮满覆盖**。单测：`.venv/bin/python -m pytest tests -q` → **49 passed**。

**随时复核任意一轮**：

```bash
uv run python scripts/verify_run.py                                     # 核验 crawl_runs 里最新一轮
uv run python scripts/verify_run.py --run-id 20261024T010952-29e2cc49    # 指定轮次
uv run python scripts/verify_run.py --no-recheck                        # 不等参考实现前进就出结论
```

四项全绿才退出码 0，否则打印 `RESULT: FAIL ❌` 并列出原因：
① 数量（`stock_snapshots` 1840 / `location_runs` 46 / `request_metrics` 92，且
`kafkaSentCount==kafkaMessageCount`、`usableCoverageRate==1.0`、`partialLocations` 与
`missingSummarySkus` 均为空）；② `(queryAddress, partNumber)` 键集合不多不少；
③ 逐条内容（门店集合 `storeNo`、逐店 `supplyStatus`、契约字段、标题）；④ Kafka 契约
（每 item 一条、`key=partNumber`、5 个 envelope 键 + 10 个 item 键，且 `collectTime`/
`reportTime` 可从 `crawl_runs` 精确重放）。

★ **判定是看方向的** —— 这点务必知道，否则会误报「我们丢数据」：参考实现是**常驻在跑的移动靶**，
它自己那一轮也会有瞬时缺口。实测多次出现「某一轮里某商圈整段 `stores` 为空（如 `北京 北京 朝阳区`、
`上海 上海 普陀区`），约 40 秒后的下一轮就补齐成 9 家 / 12 家」。因此脚本按方向分别处置：

| 差异 | 判读 | 处置 |
| --- | --- | --- |
| **参考有、我们没有** | 我们真丢了门店 | **判失败**（退出码 1） |
| **我们有、参考没有** | 参考那一轮的瞬时缺口 | 只告警，并自动等参考前进一轮后复核（最长 `--recheck-timeout`，默认 90s），以复核结果为准 |
| 逐店 `supplyStatus` 不同 | 两边采集时刻差几十秒，实时库存本来就会翻转（实测一轮 1840 条里 0~6 条，且常是同一 SKU 同一门店的一次真实补货） | 只打印差异样本，不判失败 |
| `title`/契约字段不同 | 口径或解析出问题 | 契约字段**判失败**；标题只计数（`&nbsp;` 归一后仍不同才算） |

## 11. 排障

| 现象 | 判读与处置 |
| --- | --- |
| `statusCounts` 出现 `541` | 看 `engineStats.s541` 与 `s541_proxy`：直连侧 541 → 已自动进入 IP 级封控静默期并改走代理池；代理侧 541 → 冷却出口 + 换票，波次会自动重提。若 `banCount` 持续高，先查 `JULIANG_API_URL` 余额/白名单（日志里 `surplus=`）。 |
| `[票池] 取不到可用票` / `no_ticket > 0` | 票池空了。看 `.cookie_pool/minter.log`；手动预热：`uv run python -m iphone_duo_stock.engine.cookie_minter --once --target 24`。 |
| `no_proxy > 0` / `代理池耗尽` | 池水位不足：确认 `PROXY_SPARE_TARGET(36) > PROXY_SPARE_LOW(30)`，必要时调大 `PROXY_POOL_MAX`。**绝不靠退回直连解决**（会烧本机出口配额）。 |
| `partialLocations` 非空 | 该商圈有批次在重提后仍失败 → stores 有缺口，已从 `completeLocations` 剔除，`--strict` 会退出码 2。加大 `CRAWLER_PHASE2_MAX_ROUNDS` 或 `--budget` 重跑。 |
| `missingSummarySkus` 非空 | 阶段1 概要缺失 → 这些 SKU 从该地区所有商圈消失（真丢数据）。`summaryCoverage < 0.3` 会触发写保护。 |
| `writeProtected: true` | 本轮该地区**不落库、不推 Kafka**，保留上轮完整数据。原因见 `writeProtectReasons`。 |
| HK 恒 541、CN 正常 | 票画像错了：HK 只能用 `ua_class="s"`。检查 `COOKIE_MINTER_STOREFRONT_MIX` 的 HK 占比与 `shield_mint.STOREFRONTS["HK"]`。 |
| 商圈返回 0 家门店 | 先确认是不是 `碑林区/青秀区/南明区`（合法空结果）；其它商圈则检查 location 字符串是否严格 `省 市 区` 三段。 |
| 退出码 2（`--strict`） | `usableCoverageRate != 1.0` 或超预算；数据仍已写入，按上表定位缺口后重跑。 |
| `verify_run.py` 报 `RESULT: FAIL` | 先分清方向：只有**「参考有、我们没有」**才是真丢数据（用 `location_runs.storeCount` 与 `partialLocations` 定位到商圈）；**「我们有、参考没有」**是参考实现那一轮的瞬时缺口（它自己也会漏采某商圈，下一轮补齐），脚本已自动等参考前进一轮复核，复核后仍在就确认参考实现是否还在跑。逐店 `supplyStatus` 差异永不判失败（实时库存会翻转）。详见 §10 的方向表。 |

---

## 12. 与旧实现（Playwright 版）的差异

旧版本用「一 worker 一 Chromium 一 context」在页面内 `fetch(..., credentials:"include")` 查询，
需要预热浏览器、遍历购买页，冷启动 14~30 秒，且 Cookie 与出口 IP 强绑定、无法横向扩。
现版本改为 **`curl_cffi` 复刻 TLS 指纹 + Shield 铸票 + 秒拨 IP 池**：

- 无浏览器依赖（不再需要 `playwright install chromium`、`BROWSER_CHANNEL`、`WORKER_START_TIMEOUT_SECONDS`、
  `LOCATION_CONCURRENCY`、`SESSION_LOCATION_LIMIT`、`PROXY_COUNT` 等旧变量，已从 `.env` 移除）；
- 票与 IP 解耦，可任意横向扩并发（`CRAWLER_MAX_WORKERS=64`），46 商圈实测 30~45 秒跑完；
- 商圈任务粒度从「商圈」细化到「(商圈, 批)」，失败重提更精准，静默丢批可见化。
