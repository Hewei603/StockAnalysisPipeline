# FAQ

## Is this safe to use for live trading?

No. In its default configuration, all trade plans have `executable=false` and
live trading is disabled. This software is for research and educational purposes only.

## Does it make real API calls?

By default, no. All providers use deterministic mock data. Real data requires
explicitly setting `REAL_DATA_ENABLED=true` and provider-specific flags.

## Can I add my own data provider?

Yes. See docs/providers.md and docs/plugins.md for the plugin interface.

## What LLMs are supported?

The default is MockDebateAdapter (no LLM required). OpenAI is supported via
`src/reasoning_layer/llm_client.py`. See docs/llm_reasoning.md.

## What notification services are supported?

Generic webhooks and Feishu cards. Both default to dry-run mode.
See docs/notifications.md.

## How do I replay a previous run?

```bash
cyborg-quant replay --from data/outputs/YYYY-MM-DD/run-ID/daily_run_result.json
```

## Where are outputs stored?

`data/outputs/YYYY-MM-DD/run-ID/` containing:
- `daily_report.md` — Chinese research report
- `card_payload.json` — notification payload
- `dashboard.html` — offline HTML dashboard
- `daily_run_result.json` — full structured result
- `evidence_manifest.json` — evidence chain audit
- `cache_manifest.json` — cache audit
- `metrics.json` — run metrics
- `health.json` — health status
- `decision_journal.jsonl` — per-ticker decisions
