# Replay Mode

Replay mode regenerates reports from saved run data without calling any data providers.

## Usage

```bash
# Find a previous run result
ls data/outputs/2026-06-05/

# Replay it
python run_daily.py --replay-from data/outputs/2026-06-05/run-20260605-123456-abc123/daily_run_result.json

# Or via CLI
cyborg-quant replay --from data/outputs/2026-06-05/run-20260605-123456-abc123/daily_run_result.json
```

## What replay does

1. Loads original `DailyRunResult` from JSON
2. Creates new run ID and output directory
3. Forces `executable=false` on all plans (additional safety)
4. Regenerates report, card payload, dashboard, decision journal
5. Sets `replay_mode=true` in run metadata
6. Does NOT call any data providers or external APIs

## Replay badge

The generated dashboard shows a REPLAY MODE badge when `replay_mode=true`.
