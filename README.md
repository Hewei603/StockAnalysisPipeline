# Cyborg-Quant-Pipeline

> **本 MVP 不构成投资建议。本 MVP 不会进行真实下单。MOCK/DEGRADED 数据会被风控层强制禁止真实交易。**

---

## 项目定位

Cyborg-Quant-Pipeline 是一个**本地优先、离线模拟**的 AI 量化研究与美股保证金账户风控助手。

它不是一个交易系统，而是一个**研究报告生成流水线**：

- 解析模拟保证金账户 CSV
- 生成确定性 MOCK 市场/新闻/社交/SEC 数据
- 运行 TradingAgents 风格的 bull/bear AI 辩论（MVP 使用 Mock 适配器）
- 执行不对称硬规则风控
- 生成中文每日研究报告 + 飞书/微信/OpenClaw 风格 JSON 通知卡片
- 保存完整运行结果 JSON

---

## MVP 范围

- [x] 解析 moomoo 风格保证金账户 CSV
- [x] 确定性 MOCK 数据（TSLA/NVDA/AAPL/MSFT/SPY/QQQ）
- [x] 候选股票宇宙构建（持仓 + 观察列表 + 事件评分）
- [x] Pydantic v2 严格数据契约
- [x] Bull/Bear AI 辩论适配器（确定性 Mock）
- [x] 不对称硬规则风控引擎
- [x] MOCK/DEGRADED 数据强制 NO_TRADE
- [x] 中文每日研究报告（Markdown）
- [x] 飞书/微信/OpenClaw 风格交互卡片 JSON
- [x] 完整 DailyRunResult JSON
- [x] 审计日志
- [x] 单元测试 + 端到端测试
- [x] 文件 TTL 缓存（SEC EDGAR / yfinance）
- [x] SEC EDGAR 真实数据提供商（可选开启）
- [x] yfinance 研究价格提供商（可选开启，RESEARCH_ONLY）
- [x] 证据链 ID（EVD-<hex>，确定性，可追溯）
- [x] 每次运行证据清单（evidence_manifest.json）
- [x] 每次运行缓存审计清单（cache_manifest.json）
- [x] 回放模式（--replay-from，不调用数据源）
- [x] 烟雾测试脚本（手动，不在 pytest 中）

**不在 MVP 范围内**: 真实交易、真实券商凭据、LLM 集成。

---

## 安全边界

| 规则 | 状态 |
|------|------|
| 不做真实下单 | ✅ 始终 |
| 不使用真实券商凭据 | ✅ 始终 |
| 不调用 moomoo/futu 真实 API | ✅ 始终 |
| 不提交密钥/Token/Cookie | ✅ 始终 |
| MOCK/DEGRADED 数据 → NO_TRADE | ✅ 风控层强制 |
| executable 始终为 false | ✅ MVP 硬编码 |
| 任何执行动作需人工确认 | ✅ 设计如此 |

---

## 为什么 MVP 不做真实交易

1. **数据不可信**: MVP 使用 MOCK 数据，不代表真实市场状况
2. **AI 不可信**: Mock 辩论适配器为确定性规则，非真实 LLM 推理
3. **风控优先**: 保证金账户风险极高，MVP 阶段专注于研究报告
4. **人工确认**: 任何未来实盘操作必须有人工审核和确认
5. **硬规则保障**: 即使代码 bug 导致 action=BUY，executable 始终为 false

---

## 架构图

```
run_daily.py
    │
    ▼
src/main.py (Pipeline Orchestrator)
    │
    ├── account_layer/csv_parser.py     ← 解析账户 CSV → AccountSnapshot
    │
    ├── data_layer/mock_provider.py     ← 生成 MOCK 数据
    │
    ├── discovery_layer/candidate_builder.py  ← 构建候选股票宇宙
    │
    ├── [per ticker loop]
    │   ├── TickerResearchPacket (Pydantic)
    │   ├── reasoning_layer/mock_debate_adapter.py  ← Bull/Bear 辩论
    │   └── risk_layer/risk_engine.py               ← 风控 (最终权威)
    │
    ├── report_layer/report_builder.py   ← 中文 Markdown 报告
    ├── notify_layer/card_builder.py     ← JSON 通知卡片
    └── audit_layer/logger.py            ← 审计日志
```

---

## 每一层职责

| 层 | 文件 | 职责 |
|----|------|------|
| account_layer | csv_parser.py | 解析 moomoo 风格 CSV → AccountSnapshot |
| data_layer | mock_provider.py | 确定性 MOCK 市场/新闻/社交/SEC 数据 |
| discovery_layer | candidate_builder.py | 构建候选股票宇宙（持仓+观察列表+事件） |
| reasoning_layer | mock_debate_adapter.py | Bull/Bear AI 辩论（确定性规则） |
| reasoning_layer | tradingagents_adapter.py | TradingAgents 集成（MVP 回退到 Mock） |
| risk_layer | risk_engine.py | 硬规则风控（最终权威，可覆盖 AI 建议） |
| report_layer | report_builder.py | 生成中文 Markdown 每日报告 |
| notify_layer | card_builder.py | 生成 JSON 通知卡片（飞书/微信/OpenClaw 兼容） |
| notify_layer | openclaw_adapter.py | OpenClaw 集成存根（MVP 保存到磁盘） |
| execute_layer | manual_broker.py | 人工操作指引（不下单） |
| execute_layer | paper_broker.py | 模拟交易（需 PAPER_TRADING_ENABLED=true） |
| execute_layer | moomoo_placeholder.py | moomoo 集成存根（MVP 完全禁用） |
| audit_layer | logger.py | 审计日志（不含密钥） |
| schemas.py | — | 全部 Pydantic v2 数据契约 |
| config.py | — | 配置加载（.env 或默认值） |

---

## external/OpenClaw 的使用方式

> **可选**: `external/OpenClaw` 是本地参考仓库，CI 和默认流水线无需其存在即可运行。

OpenClaw 是 TypeScript/Node.js 多渠道 AI 网关（external/openclaw-main/）。

**MVP 中**: 参考其通知/渠道/网关设计思路，不直接导入。

**将来集成步骤**:
1. 将 OpenClaw 作为 sidecar 服务运行（docker-compose）
2. card_builder.py 生成 card_payload.json
3. openclaw_adapter.py 中 POST 到 OpenClaw REST 端点
4. OpenClaw 路由到飞书/微信/Slack/Discord

详见 `MODULE_INVENTORY.md` 和 `src/notify_layer/openclaw_adapter.py`。

---

## external/TradingAgents 的使用方式

> **可选**: `external/TradingAgents` 是本地参考仓库，CI 和默认流水线无需其存在即可运行。

TradingAgents 是 Python LangGraph 多智能体金融框架（external/TradingAgents-main/）。

**MVP 中**: 参考其 bull/bear 辩论架构，用 MockDebateAdapter 替代（无 LLM API Key）。

**将来集成步骤**:
1. 配置 LLM API Key（OpenAI/Anthropic/Gemini）
2. 修改 TradingAgentsAdapter 以真实调用 TradingAgentsGraph
3. 保持风控层作为最终权威（即使 TradingAgents 输出 BUY，MOCK 数据仍会拦截）

详见 `MODULE_INVENTORY.md` 和 `src/reasoning_layer/tradingagents_adapter.py`。

---

## 快速开始

```bash
# 1. 创建虚拟环境
python -m venv .venv

# macOS/Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行每日流水线
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv

# 4. 运行测试
pytest -q
```

---

## 输出文件说明

每次运行在 `data/outputs/YYYY-MM-DD/<run_id>/` 下生成三个文件：

| 文件 | 说明 |
|------|------|
| `daily_report.md` | 中文每日研究报告（Markdown） |
| `card_payload.json` | 飞书/微信/OpenClaw 风格通知卡片 |
| `daily_run_result.json` | 完整运行结果（所有 Pydantic 模型序列化） |

日志保存在 `data/logs/<run_id>.log`。

---

## 如何改 watchlist

编辑 `.env` 文件（从 `.env.example` 复制）：

```
WATCHLIST=TSLA,NVDA,AAPL,MSFT,SPY,QQQ,AMZN,META
```

---

## 如何加入真实 SEC provider

1. 在 `src/data_layer/` 下创建 `sec_provider.py`，继承 `DataProvider`
2. 实现 `get_filing_events()` 调用 SEC EDGAR API
3. 在 `src/main.py` 中根据 `APP_ENV` 选择 provider

---

## 如何加入真实行情 provider

1. 在 `src/data_layer/` 下创建 `yfinance_provider.py` 或 `alpha_vantage_provider.py`
2. 继承 `DataProvider`，实现 `get_market_snapshot()`
3. 注意: 真实行情数据 `data_mode=LIVE`，风控层不再强制 NO_TRADE

---

## 如何加入飞书/微信/OpenClaw 通知

1. 启动 OpenClaw 服务（参考 external/openclaw-main/docker-compose.yml）
2. 修改 `src/notify_layer/openclaw_adapter.py`，将 `render_or_save_payload` 改为 POST 请求
3. 配置渠道 Token 到 `.env`（不要提交到 git）

---

## 如何加入 moomoo paper trading

1. 安装 futu-api: `pip install futu-api`
2. 启动本地 OpenD 守护进程
3. 设置 `PAPER_TRADING_ENABLED=true`
4. 修改 `src/execute_layer/paper_broker.py` 调用 futu-api
5. **仍然**保持 `LIVE_TRADING_ENABLED=false`，先用模拟账户验证

---

## Linux crontab 示例

```cron
# 每个工作日美股收盘后（东部时间 16:30 = UTC 20:30）运行
30 20 * * 1-5 /path/to/.venv/bin/python /path/to/run_daily.py \
  --account-csv /path/to/data/sample_account/sample_margin_account.csv \
  >> /path/to/data/logs/cron.log 2>&1
```

---

## Windows Task Scheduler 示例

```xml
<!-- 基本设置 -->
<!-- 程序: C:\path\to\.venv\Scripts\python.exe -->
<!-- 参数: run_daily.py --account-csv data\sample_account\sample_margin_account.csv -->
<!-- 起始位置: C:\path\to\AItrade -->
<!-- 触发器: 每个工作日 20:30 -->
```

---

## MVP-1A：真实数据接入基础

本节说明 MVP-1A 新增的真实数据接入能力。**默认仍为离线 MOCK 模式**，所有真实数据提供商需通过配置显式开启。

### 新增能力

| 能力 | 说明 |
|------|------|
| 文件缓存 | `src/data_layer/cache.py`：TTL 文件缓存，避免重复网络请求 |
| SEC EDGAR 提供商 | `src/data_layer/sec_provider.py`：通过 `urllib` 获取 SEC 申报事件 |
| yfinance 价格提供商 | `src/data_layer/yfinance_provider.py`：研究用途行情快照（懒加载） |
| 提供商注册表 | `src/data_layer/provider_registry.py`：根据配置选择活跃提供商 |
| 数据质量评分 | `src/data_layer/data_quality.py`：0–1 质量评分，指导 AI 辩论置信度 |
| 外部仓库完整性清单 | `src/external_manifest.py`：SHA256 扫描 external/ 以验证未被修改 |
| SourceTrust 枚举 | HIGH / MEDIUM / LOW / RESEARCH_ONLY / MOCK_ONLY / UNKNOWN |
| ProviderType 枚举 | PRICE / SEC / NEWS / SOCIAL / MOCK 等 |

### 如何开启 SEC EDGAR 真实数据

SEC EDGAR 为公开免费接口，仅需 User-Agent 即可访问：

```bash
# 在 .env 中设置
REAL_DATA_ENABLED=true
SEC_PROVIDER_ENABLED=true
SEC_USER_AGENT=YourAppName your@email.com
```

- 申报事件缓存 24 小时（`SEC_CACHE_TTL_SECONDS=86400`）
- 缓存存储于 `data/cache/sec/`
- 速率限制默认 5 请求/秒（`SEC_RATE_LIMIT_PER_SECOND=5`）
- 网络失败时自动降级为 DEGRADED 数据

**SEC 公平访问要求**：务必在 `SEC_USER_AGENT` 中填写真实应用名和联系邮箱，遵守 SEC 使用条款。

### 如何开启 yfinance 研究价格数据

yfinance 为研究用途（`SourceTrust=RESEARCH_ONLY`），不驱动可执行交易：

```bash
# 1. 安装额外依赖
pip install -r requirements-realdata.txt

# 2. 在 .env 中设置
REAL_DATA_ENABLED=true
YFINANCE_PROVIDER_ENABLED=true
```

- 价格快照缓存 15 分钟（`YFINANCE_CACHE_TTL_SECONDS=900`）
- 缓存存储于 `data/cache/yfinance/`
- 即使使用 yfinance 数据，`executable` 始终为 `false`
- yfinance 未安装时自动降级，不影响主流程

**研究用途免责声明**：yfinance 数据来源为 Yahoo Finance，可能有延迟或不准确，仅用于研究参考，不代表真实市场价格，不构成交易建议。

### 恢复离线 Mock 模式

如需回退到完全离线的 MOCK 模式：

```bash
# 在 .env 中设置（或删除 REAL_DATA_ENABLED 行）
REAL_DATA_ENABLED=false
```

所有数据将回到确定性 MOCK 数据源，无需网络连接。

### 缓存系统说明

| 目录 | 内容 | TTL |
|------|------|-----|
| `data/cache/sec/` | SEC EDGAR 申报数据 | 24 小时 |
| `data/cache/yfinance/` | yfinance 价格快照 | 15 分钟 |
| `data/manifests/` | 外部仓库完整性清单 | 每次运行更新 |

缓存以 `<sha256(key)>.data.json` 和 `<sha256(key)>.meta.json` 对存储，元数据中含缓存时间戳。

### 新增文件 (MVP-1A)

| 文件 | 说明 |
|------|------|
| `src/data_layer/cache.py` | 文件 TTL 缓存工具 |
| `src/data_layer/sec_provider.py` | SEC EDGAR 申报提供商（urllib only） |
| `src/data_layer/yfinance_provider.py` | yfinance 研究价格提供商（懒加载） |
| `src/data_layer/provider_registry.py` | 提供商注册表（根据配置选择活跃提供商） |
| `src/data_layer/data_quality.py` | 数据质量评分函数 |
| `src/external_manifest.py` | external/ 仓库 SHA256 完整性清单 |
| `requirements-realdata.txt` | 真实数据可选依赖（yfinance） |
| `tests/test_cache.py` | 缓存单元测试 |
| `tests/test_external_manifest.py` | 外部清单单元测试 |
| `tests/test_provider_registry.py` | 提供商注册表单元测试 |
| `tests/test_sec_provider.py` | SEC 提供商离线单元测试（无真实网络） |
| `tests/test_yfinance_provider.py` | yfinance 提供商离线单元测试 |
| `tests/test_data_quality.py` | 数据质量评分单元测试 |

### Schema 变更 (MVP-1A，SCHEMA_VERSION=0.2.0)

| 模型 | 变更 |
|------|------|
| `SourceTrust` | 新枚举：HIGH/MEDIUM/LOW/RESEARCH_ONLY/MOCK_ONLY/UNKNOWN |
| `ProviderType` | 新枚举：PRICE/NEWS/SEC/SOCIAL/ACCOUNT/REASONING/RISK/NOTIFY/EXECUTE/MOCK |
| `RawSourceRecord` | 新模型：source_type, source_name, source_trust, url, fetched_at, data_mode, cache_path, raw_payload_hash |
| `ProviderHealthReport` | 新字段：source_trust, fetched_at, cache_hit, cache_path, records_returned |
| `TickerResearchPacket` | 新字段：source_records (list[RawSourceRecord]) |
| `DailyRunResult` | 新字段：external_manifest_path |

---

## MVP-1B：证据链、缓存审计与回放模式

本节说明 MVP-1B 新增的证据链追踪、每次运行缓存审计、回放模式及真实数据手动烟雾测试能力。

### 新增能力

| 能力 | 说明 |
|------|------|
| 证据 ID | 每条数据生成确定性 `EVD-<8位hex>` 证据编号，可追溯来源 |
| EvidenceStore | 每次运行收集所有证据条目，生成 `evidence_manifest.json` |
| CacheManifest | 每次运行审计文件缓存状态，生成 `cache_manifest.json` |
| 回放模式 | `--replay-from PATH` 从已保存的 JSON 重新生成报告/卡片，不调用数据源 |
| 无证据链硬拦截 | 若 AI 建议激进操作但无关联证据 ID，风控强制 NO_TRADE |
| 过期缓存硬拦截 | 若缓存已过期且 AI 建议激进操作，风控强制 NO_TRADE |
| 研究用途拦截 | yfinance 数据标记 RESEARCH_ONLY，永远无法驱动可执行交易 |
| 烟雾测试脚本 | `scripts/smoke_sec_provider.py` 和 `scripts/smoke_yfinance_provider.py`：手动真实网络测试 |

### 证据 ID 机制

每条市场快照、新闻事件、社交事件、申报事件在采集时都被分配一个唯一证据 ID：

```
EVD-<sha256[:8]>
```

ID 由以下字段的 SHA-256 哈希生成（截取前 8 位十六进制）：
- `source_type`（PRICE/NEWS/FILING/SOCIAL）
- `source_name`（提供商名称）
- `ticker`（大写）
- 时间戳（截断到分钟）
- 标题/表单类型/URL 前缀（取可用项）
- payload 哈希（若有）

**同一数据来源、同一时间窗口内的相同条目，始终生成相同的证据 ID**，确保回放和重跑不会产生重复条目。

### 输出文件（MVP-1B 新增）

每次运行在 `data/outputs/YYYY-MM-DD/<run_id>/` 下额外生成：

| 文件 | 说明 |
|------|------|
| `evidence_manifest.json` | 所有证据条目清单（来源、可信度、数据模式、证据 ID） |
| `cache_manifest.json` | 缓存条目审计（是否存在、是否过期、payload 哈希） |

### 回放模式

回放模式从已保存的 `daily_run_result.json` 重新生成报告和卡片，**不调用任何数据提供商**：

```bash
# 先运行正常流水线
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv

# 找到生成的 daily_run_result.json 路径（见输出中的 "Run Result JSON" 行）
# 然后回放
python run_daily.py --replay-from data/outputs/2026-06-05/run-xxx/daily_run_result.json
```

回放运行的特征：
- `run_id` 以 `replay-` 开头（如 `replay-20260605-235031-c36077`）
- `run_metadata.replay_mode = true`
- `run_metadata.replayed_from_run_id` 保存原始 run_id
- 报告中包含 `## 回放模式` 标注段落
- 卡片 JSON `mode` 字段为 `"REPLAY_MODE"`
- 所有计划 `executable = false`（与正常模式相同）

### 烟雾测试脚本

这两个脚本用于**手动验证真实网络数据提供商是否可访问**，不在 pytest 自动收集范围内：

```bash
# SEC EDGAR 烟雾测试（不需要 API Key，需网络）
python scripts/smoke_sec_provider.py --tickers AAPL,MSFT --user-agent "YourName your@email.com"

# yfinance 烟雾测试（需先安装 requirements-realdata.txt）
pip install -r requirements-realdata.txt
python scripts/smoke_yfinance_provider.py --tickers AAPL,MSFT
```

结果保存至 `data/outputs/smoke/sec_<ts>.json` 和 `data/outputs/smoke/yfinance_<ts>.json`。

**为什么不在 pytest 中运行这些脚本？**

这两个脚本会发出真实的网络请求。在 CI 或无网络环境下运行会导致测试不稳定（flaky），且可能触发 SEC EDGAR 速率限制。`pytest.ini` 将 `testpaths` 限定为 `tests/`，scripts/ 目录不会被自动收集。

### MVP-1B 风控新规则

| 规则 | 触发条件 | 结果 |
|------|----------|------|
| `NO_EVIDENCE_CHAIN` | AI 建议激进操作（BUY/TRIM/SHORT）但 `signal.evidence_ids` 为空 | `final_action=NO_TRADE, executable=false` |
| `STALE_OR_EXPIRED_CACHE` | 缓存已过期且 AI 建议激进操作 | `final_action=NO_TRADE, executable=false` |
| `RESEARCH_ONLY_PRICE_NOT_EXECUTABLE` | 价格数据来源为 `SourceTrust.RESEARCH_ONLY`（yfinance） | `final_action=NO_TRADE, executable=false` |

以上规则在 `MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING` 之后按序执行。

### Schema 变更 (MVP-1B，SCHEMA_VERSION=0.3.0)

| 模型 | 变更 |
|------|------|
| `EvidenceItem` | 新模型：evidence_id, ticker, source_type, source_name, source_trust, data_mode, fetched_at, payload 元数据 |
| `EvidenceManifest` | 新模型：schema_version, run_id, generated_at, evidence_items |
| `CacheItem` | 新模型：provider_name, provider_type, key, cache_path, exists, created_at, expires_at, is_expired, payload_hash |
| `CacheManifest` | 新模型：schema_version, run_id, generated_at, cache_items |
| `MarketSnapshot` | 新字段：`evidence_ids: list[str]` |
| `NewsEvent` | 新字段：`evidence_ids: list[str]` |
| `SocialEvent` | 新字段：`evidence_ids: list[str]` |
| `FilingEvent` | 新字段：`evidence_ids: list[str]` |
| `TickerResearchPacket` | 新字段：`evidence_ids: list[str]` |
| `AIDebateSignal` | 新字段：`evidence_ids: list[str]` |
| `RunMetadata` | 新字段：`replay_mode`, `replayed_from_run_id`, `replayed_at` |
| `DailyRunResult` | 新字段：`evidence_manifest_path`, `cache_manifest_path` |

### 新增文件 (MVP-1B)

| 文件 | 说明 |
|------|------|
| `src/evidence_layer/evidence_ids.py` | 确定性证据 ID 生成（SHA-256） |
| `src/evidence_layer/evidence_store.py` | 运行级证据收集与写入 |
| `src/data_layer/cache_manifest.py` | 运行级缓存审计清单构建与写入 |
| `scripts/smoke_sec_provider.py` | SEC EDGAR 手动烟雾测试脚本（真实网络，不做交易） |
| `scripts/smoke_yfinance_provider.py` | yfinance 手动烟雾测试脚本（真实网络，不做交易） |
| `tests/test_evidence_store.py` | EvidenceStore 与证据 ID 单元测试 |
| `tests/test_cache_manifest.py` | CacheManifest 构建与写入单元测试 |
| `tests/test_replay_mode.py` | 回放模式端到端单元测试 |
| `tests/test_smoke_scripts.py` | 烟雾脚本存在性与配置合规测试 |

---

## MVP-0.1 验收基线

本节记录 MVP-0.1 硬化验收的通过标准与结果。

### 验收检查项

| 检查项 | 标准 | 状态 |
|--------|------|------|
| 安全默认值 | `REPORT_ONLY=true`, `LIVE_TRADING_ENABLED=false`, `PAPER_TRADING_ENABLED=false` | ✅ |
| MOCK 数据阻断 | `data_mode=MOCK/DEGRADED` → `final_action=NO_TRADE\|WATCH`, `executable=false` | ✅ |
| 所有计划不可执行 | `RiskAdjustedTradePlan.executable` 始终为 `false` | ✅ |
| 确认按钮禁用 | `CONFIRM_EXECUTE.enabled=false` 始终成立 | ✅ |
| Schema 版本 | `DailyRunResult.schema_version`、卡片 JSON、报告均携带版本号 | ✅ |
| 运行元数据 | `RunMetadata` 含 app_env/report_only/live_trading/provider_names | ✅ |
| 提供商健康摘要 | `ProviderHealthReport` 列表附在结果和卡片中 | ✅ |
| UTF-8 中文完整 | JSON 和 Markdown 均以 UTF-8 写入，中文字符不乱码 | ✅ |
| 确定性测试模式 | `FIXED_NOW=` / `RUN_DATE=` 可固定时间戳 | ✅ |
| 外部仓库路径灵活 | `src/external_repos.py` 同时支持 OpenClaw/openclaw-main、TradingAgents/TradingAgents-main | ✅ |
| 外部仓库未修改 | `external/` 下无任何文件被修改 | ✅ |
| 无重型依赖泄漏 | 导入 src/ 不会触发 yfinance/langgraph/questionary 等重型依赖 | ✅ |
| 验证命令通过 | `python run_daily.py ...` 和 `pytest -q` 均 pass | ✅ |

### 新增文件 (MVP-0.1)

| 文件 | 说明 |
|------|------|
| `src/external_repos.py` | 外部仓库路径检测工具，支持多种命名约定 |
| `tests/test_hardening.py` | MVP-0.1 验收硬化测试（安全默认值、不变量、UTF-8、确定性模式） |
| `tests/test_external_repos.py` | 外部仓库检测工具的单元测试 |

### 新增 Schema 字段 (MVP-0.1)

| 模型 | 新字段 |
|------|--------|
| `DailyRunResult` | `schema_version`, `run_metadata`, `provider_health` |
| `RunMetadata` | 新模型：app_env, report_only, live_trading_enabled, paper_trading_enabled, provider_names |
| `ProviderHealthReport` | 新模型：provider_name, provider_type, data_mode, status, tickers_served, error_message |

### 确定性测试模式

测试或 CI 中可以通过环境变量固定时间：

```bash
# 固定精确时间戳
FIXED_NOW=2026-01-15T20:00:00Z python run_daily.py ...

# 仅固定日期（使用当天零点 UTC）
RUN_DATE=2026-01-15 python run_daily.py ...
```

---

## 风险声明

- **本 MVP 不构成投资建议。**
- **本 MVP 不会进行真实下单。**
- **MOCK/DEGRADED 数据会被风控层强制禁止真实交易。**
- 所有分析基于模拟数据，不代表真实市场状况。
- 投资涉及重大风险，过往表现不代表未来结果。
- 在进行任何投资决策前，请咨询持牌金融顾问。
