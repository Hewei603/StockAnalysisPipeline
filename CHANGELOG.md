# Changelog

All notable changes to this project will be documented in this file.

## [v1.0.0-rc1] - 2026-06-05

### Added
- Enterprise risk rules: BLOCK_SHORT_SELLING, BLOCK_LOW_PRICE_STOCKS, EARNINGS_EVENT_RISK_REDUCTION, HIGH_MARGIN_USAGE_REDUCES_RISK, CASH_BUFFER_REQUIREMENT, MAX_DAILY_TRADE_COUNT, BLOCK_OPTIONS, BLOCK_LEVERAGED_ETF_BUY
- Plugin architecture (src/core/plugin.py) with formal protocol base classes
- HMAC-signed approval token system (src/approval_layer/)
- LocalPaperBrokerAdapter with ledger.jsonl (src/execute_layer/)
- LLM client interface + FakeLLMClient (src/reasoning_layer/llm_client.py)
- Evidence-bound adapter (src/reasoning_layer/evidence_bound_adapter.py)
- Generic webhook + Feishu card notification adapters (src/notify_layer/)
- Static offline dashboard (src/dashboard_layer/)
- Observability layer: metrics.json, health.json, run summary table (src/observability_layer/)
- Decision journal (src/backtest_layer/decision_journal.py)
- Run evaluator (src/backtest_layer/evaluator.py)
- CLI package (src/cli/) with cyborg-quant entry point
- YAML config support (config/default.yaml)
- pyproject.toml packaging
- Core utilities package (src/core/)

## [v0.3.0] - MVP-1B

### Added
- Evidence chain (evidence_ids on all data objects)
- Cache audit and replay mode
- Smoke scripts for SEC and yfinance providers
- Evidence manifest, cache manifest

## [v0.2.0] - MVP-1A

### Added
- Real data ingestion (SEC EDGAR, yfinance)
- Cache layer with TTL
- External repo manifest (OpenClaw, TradingAgents)
- Provider registry and health reporting

## [v0.1.0] - MVP-0

### Added
- Offline mock report-only pipeline
- Pydantic v2 schemas (DailyRunResult, etc.)
- MockDataProvider, MockDebateAdapter
- Risk engine (apply_risk)
- Chinese daily report builder
- Card payload builder
- CSV account parser
- Logging infrastructure
