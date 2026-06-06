# Demo Walkthrough

## Quick start

```bash
# Install dependencies
pip install -r requirements.txt

# Run demo (uses sample account CSV and mock data)
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv

# Or via CLI
cyborg-quant demo
```

## What happens

1. Account CSV is parsed (sample margin account)
2. Mock data provider generates market snapshots, news, and filings
3. MockDebateAdapter runs bull/bear debate for each ticker
4. Risk engine applies hard rules (all plans get executable=false)
5. Chinese research report is generated
6. Static dashboard HTML is generated
7. Metrics and health JSON are written

## Outputs

All outputs go to `data/outputs/YYYY-MM-DD/run-ID/`:
- `daily_report.md` — Chinese research report
- `dashboard.html` — Open in browser for visual summary
- `daily_run_result.json` — Full structured data
- `metrics.json` — Run statistics
- `decision_journal.jsonl` — Per-ticker decisions

## Replay

```bash
cyborg-quant replay --from data/outputs/YYYY-MM-DD/run-ID/daily_run_result.json
```

## Validate config

```bash
cyborg-quant validate-config
```
