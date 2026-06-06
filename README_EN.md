# Cyborg-Quant-Pipeline (English)

> **Not financial advice. No live trading. MOCK/DEGRADED data is always blocked by the risk layer.**

## What is this?

Cyborg-Quant-Pipeline is a **local-first, offline-capable** AI quant research and
US stock margin account risk-control assistant.

It is **not a trading system**. It is a **research report generation pipeline**:

- Parse a simulated margin account CSV
- Generate deterministic MOCK market/news/social/SEC data (or real data if enabled)
- Run TradingAgents-style bull/bear AI debate (MockDebateAdapter by default)
- Apply asymmetric hard-rule risk control
- Generate Chinese daily research report + Feishu/generic webhook card payload
- Generate an offline HTML dashboard
- Save full structured run result JSON with evidence chain

## Quick Start

```bash
# Install
pip install -r requirements.txt
pip install -e .

# Run demo
cyborg-quant demo

# Or directly
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv
```

## Docker Quick Start

```bash
docker build -t cyborg-quant-pipeline .
docker run -v $(pwd)/data:/app/data cyborg-quant-pipeline
```

## Safety First

All plans have `executable=false`. Live trading is disabled.
MOCK/DEGRADED data always results in NO_TRADE or WATCH.

See [DISCLAIMER.md](DISCLAIMER.md) and [docs/safety_model.md](docs/safety_model.md).

## Architecture

```
CLI → main.py → account_layer → data_layer → discovery_layer
   → evidence_layer → reasoning_layer → risk_layer (final authority)
   → report_layer + notify_layer + dashboard_layer + observability_layer
```

## What's enabled by default

| Feature | Default |
|---|---|
| Mock data | Yes |
| Real data (yfinance/SEC) | No (opt-in) |
| LLM reasoning | No (MockDebateAdapter) |
| Notifications | No (dry-run) |
| Live trading | NEVER in MVP |
| Paper trading | No |

## Output files

Each run produces in `data/outputs/YYYY-MM-DD/run-ID/`:

- `daily_report.md` — Chinese research report
- `dashboard.html` — Offline HTML dashboard
- `card_payload.json` — Notification card payload
- `daily_run_result.json` — Full structured result
- `evidence_manifest.json` — Evidence chain audit
- `metrics.json` — Run statistics
- `health.json` — Health status
- `decision_journal.jsonl` — Per-ticker decisions

## CLI Commands

```bash
cyborg-quant demo                                          # Run with sample account
cyborg-quant daily --account-csv path/to/account.csv      # Run with custom account
cyborg-quant replay --from path/to/daily_run_result.json  # Replay saved run
cyborg-quant validate-config                              # Validate config
cyborg-quant inspect-run path/to/run/                     # Inspect saved run
```

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

See [DISCLAIMER.md](DISCLAIMER.md). This is not financial advice.
