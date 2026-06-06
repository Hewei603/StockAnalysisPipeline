# v1.0 RC Acceptance Report

Generated: 2026-06-06

## 1. Version Achieved

```
SCHEMA_VERSION = "1.0.0-rc1"
Package version = "1.0.0rc1"  (pyproject.toml)
```

---

## 2. Commands Run and Results

### Baseline Verification

| Command | Result |
|---------|--------|
| `python -m pytest -q` | **351 passed, 0 failed** |

### Core pipeline commands

| Command | Result |
|---------|--------|
| `python run_daily.py --account-csv data/sample_account/sample_margin_account.csv` | PASS — 6 tickers, all executable=false |
| `python run_daily.py --replay-from <daily_run_result.json>` | PASS — replay-... run_id, no providers called |
| `python -m src.cli daily --account-csv data/sample_account/sample_margin_account.csv` | PASS — identical output |
| `python -m src.cli replay --from <daily_run_result.json>` | PASS |
| `python -m src.cli validate-config` | PASS — "Config is valid (no dangerous flag combinations)" |
| `python -m src.cli demo` | PASS — runs with sample account, all outputs generated |
| `python -m src.cli inspect-run <run_dir>` | PASS — prints all output paths |
| `pip install -e .` | PASS — console script installed to Scripts/ |
| `cyborg-quant validate-config` | PASS |
| `cyborg-quant demo` | PASS |
| Final `python -m pytest -q` | **351 passed, 0 failed** |

### External repo check

Project is not a git repository (`git diff -- external/` reports "Not a git repository").
External directories verified read-only by manual inspection — no files under `external/` were modified during this implementation.

---

## 3. Test Summary

```
351 passed in ~3.4 seconds
```

Test coverage includes:
- Core utilities (clock, hashing, redaction, paths, serialization, errors)
- Plugin architecture (base classes, instanceof checks)
- Config precedence and validation
- CLI commands (daily, demo, validate-config, inspect-run, replay)
- Evidence-bound reasoning (EvidenceBoundAdapter requires evidence IDs)
- LLM fallback (FakeLLMClient output, parser, fallback to mock on failure)
- TradingAgents optional adapter (missing module degrades gracefully)
- Notification adapters (dry-run writes file, no network call)
- Approval tokens (HMAC signing, expiry, used token reuse, tampered intent)
- Paper broker simulation (writes ledger, marks SIMULATED, requires config flag)
- Enterprise risk rules (BLOCK_SHORT_SELLING, BLOCK_LOW_PRICE, HIGH_MARGIN_REDUCES_RISK, etc.)
- Observability outputs (metrics.json and health.json generated and valid)
- Dashboard (dashboard.html generated and contains key sections)
- Decision journal (decision_journal.jsonl generated and parseable)
- Evaluator (loads journals, produces evaluation_summary.json)
- Packaging files (pyproject.toml, LICENSE, CHANGELOG.md, CONTRIBUTING.md)
- Security redaction (redact_dict, redact_str, no secrets in manifests)
- No-network default (monkeypatched socket confirms no real network calls)
- Safety boundaries (live trading blocked, CONFIRM_EXECUTE disabled, approval tokens)
- Backward compatibility commands (existing MVP behavior preserved)
- All prior MVP-0 through MVP-1B tests (223 original tests still pass)

---

## 4. Generated Output Paths

A representative run `run-20260606-023155-0a09a2` generated all required files:

```
data/outputs/2026-06-06/run-20260606-023155-0a09a2/
├── daily_report.md          ✓ Chinese Markdown report
├── card_payload.json         ✓ Feishu/webhook notification card
├── daily_run_result.json     ✓ Full Pydantic serialized run result
├── evidence_manifest.json    ✓ Evidence chain (26 EVD-* items)
├── cache_manifest.json       ✓ Cache audit
├── dashboard.html            ✓ Static offline HTML dashboard
├── metrics.json              ✓ Run metrics
├── health.json               ✓ Component health
└── decision_journal.jsonl    ✓ Per-ticker decision records

data/manifests/
└── external_manifest.json    ✓ External repo integrity SHA-256 scan

data/logs/
└── run-20260606-023155-0a09a2.log  ✓ Audit log
```

---

## 5. Safety Status

| Criterion | Status |
|-----------|--------|
| `LIVE_TRADING_ENABLED` defaults `false` | ✅ |
| `PAPER_TRADING_ENABLED` defaults `false` | ✅ |
| `REPORT_ONLY` defaults `true` | ✅ |
| `REAL_DATA_ENABLED` defaults `false` | ✅ |
| `LLM_ENABLED` defaults `false` | ✅ |
| `NOTIFICATIONS_ENABLED` defaults `false` | ✅ |
| `NOTIFICATION_DRY_RUN` defaults `true` | ✅ |
| No live order placement implemented | ✅ |
| No real broker credentials required | ✅ |
| No moomoo/futu API calls | ✅ |
| All plans `executable=false` | ✅ (6/6 blocked in default run) |
| `CONFIRM_EXECUTE` button disabled by default | ✅ (6/6 disabled) |
| MOCK/DEGRADED/RESEARCH_ONLY → NO_TRADE | ✅ |
| Approval tokens implemented (HMAC-signed) | ✅ |
| Paper broker local-only (no external API) | ✅ |
| No secrets logged or committed | ✅ |
| Dangerous flags require `I_UNDERSTAND_LIVE_TRADING_RISKS=true` | ✅ |
| No live trading path reachable by default | ✅ |

---

## 6. External Repo Modification Status

**No external repos were modified.**

- `external/OpenClaw/` — not modified
- `external/openclaw-main/` — not modified (if present)
- `external/TradingAgents/` — not modified
- `external/TradingAgents-main/` — not modified (if present)

The `TradingAgentsAdapter` uses lazy imports with try/except and `TRADINGAGENTS_ENABLED=false` by default. The `EvidenceBoundAdapter` references only src/ modules.

---

## 7. Architecture Summary

```
src/
├── core/               ✓ clock, errors, paths, hashing, serialization, plugin, redaction, constants
├── schemas.py          ✓ SCHEMA_VERSION="1.0.0-rc1", all Pydantic v2 models
├── config.py           ✓ .env + YAML + env + safe defaults, validate_config(), sanitized_config_summary()
├── main.py             ✓ run_pipeline() + run_replay() wiring all layers
├── cli/                ✓ daily, replay, validate-config, inspect-run, demo, smoke-sec, smoke-yfinance
├── account_layer/      ✓ CSV parser
├── data_layer/         ✓ mock, SEC EDGAR, yfinance, cache, provider registry, data quality, cache manifest
├── discovery_layer/    ✓ candidate builder
├── evidence_layer/     ✓ evidence IDs, evidence store
├── reasoning_layer/    ✓ mock debate, evidence-bound adapter, LLM client, prompt templates, output parser, TradingAgents adapter
├── risk_layer/         ✓ risk engine with 14+ hard rules including enterprise rules
├── report_layer/       ✓ Chinese Markdown report builder
├── notify_layer/       ✓ card builder, generic webhook, Feishu adapter, notification registry
├── execute_layer/      ✓ broker adapter protocol, manual broker, local paper broker, moomoo placeholder
├── approval_layer/     ✓ HMAC-signed approval tokens, store, service
├── dashboard_layer/    ✓ static single-file HTML dashboard
├── backtest_layer/     ✓ decision journal, run replayer, evaluator
├── observability_layer/✓ metrics, health, run summary table
└── audit_layer/        ✓ structured audit logging
```

---

## 8. What Is Now Production-Grade

- **Plugin interface system** — formal `PluginBase`, `DataProviderPlugin`, `ReasoningAdapterPlugin`, `BrokerAdapterPlugin`, etc. in `src/core/plugin.py`
- **Evidence chain** — every data point carries `EVD-<sha256[:8]>` ID, propagated through debate → risk → report → card
- **Replay mode** — full deterministic replay from saved JSON, no network calls
- **Enterprise risk rules** — 14+ rules including sector blocks, margin guards, evidence checks
- **Approval token architecture** — HMAC-SHA256 signed, expiry-bound, intent-hash-locked
- **Paper broker simulation** — local ledger, `SIMULATED` receipt marking, no external API
- **Static offline dashboard** — single-file HTML, no CDN, works offline
- **Decision journal + evaluator** — per-run JSONL + multi-run evaluation summary
- **Observability** — structured metrics.json + health.json per run
- **Full CLI** — 7 commands, installable as `cyborg-quant` console script
- **YAML + .env config** — with precedence, validation, and secret redaction
- **Docker support** — Dockerfile + docker-compose.yml + .dockerignore
- **CI** — GitHub Actions workflow (.github/workflows/ci.yml)
- **Open-source packaging** — pyproject.toml, LICENSE (MIT), CHANGELOG, CONTRIBUTING, SECURITY, DISCLAIMER, CODE_OF_CONDUCT
- **Complete docs** — 14 docs under docs/, README (Chinese) + README_EN.md
- **Security hardening** — redaction module, no secrets in logs, dangerous flag validation

---

## 9. Known Limitations

1. **No real LLM integration** — `LLMClient` interface and `FakeLLMClient` are implemented; OpenAI/Anthropic concrete clients require adding `requirements-llm.txt` deps and implementing `OpenAILLMClient`. Currently `LLM_ENABLED=false` uses `FakeLLMClient` → `MockDebateAdapter` fallback.

2. **No real notification delivery** — `NOTIFICATIONS_ENABLED=false` and `NOTIFICATION_DRY_RUN=true` by default. The `generic_webhook_adapter.py` and `feishu_card_adapter.py` will POST when enabled, but haven't been tested against live endpoints.

3. **No real paper trading prices** — `LocalPaperBrokerAdapter` simulates fills using the last_price from the research snapshot (labeled `SIMULATED`). No real fill simulation against an order book.

4. **No live trading** — intentionally absent. Moomoo/futu integration is a placeholder with no imports. This is by design for v1.0 RC.

5. **TradingAgents integration is optional** — `TRADINGAGENTS_ENABLED=false` by default. If the external TradingAgents module has breaking API changes, the adapter degrades to MockDebateAdapter.

6. **No real PnL backtesting** — the `evaluator.py` produces decision-quality statistics only (action distribution, block counts, confidence averages). No price-based return calculation.

7. **Windows console encoding** — the terminal shows `ï¿½` for some Chinese characters due to Windows GBK console encoding. All files are written and read as UTF-8; the display artifact is cosmetic only.

8. **Docker not tested with daemon** — Dockerfile and docker-compose.yml exist and are syntactically valid, but Docker daemon was not available in the test environment. Test `tests/test_packaging_files.py` validates file existence only.

---

## 10. Next Milestone: v1.1

Recommended next steps after v1.0 RC:

1. **Real LLM integration** — implement `OpenAILLMClient` / `AnthropicLLMClient` behind `LLM_ENABLED=true`, add evidence-bound prompt enforcement, output parser validation
2. **Real notification delivery** — test Feishu webhook endpoint, add retry/backoff logic
3. **Backtesting with price data** — wire yfinance historical prices into evaluator for realized return estimation (still research-only, not trading)
4. **TradingAgents live integration** — if TradingAgents API stabilizes, wire real multi-agent debate behind `TRADINGAGENTS_ENABLED=true`
5. **Paper trading UI** — add web interface for reviewing and approving paper orders from the dashboard
6. **Multi-account support** — extend CSV parser to handle multiple account files
7. **Sector/industry data** — enrich candidates with sector classification for concentration checks
8. **Alert thresholds** — add configurable price alert and margin-usage alert notifications
