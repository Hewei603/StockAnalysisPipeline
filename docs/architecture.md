# Architecture

Cyborg-Quant-Pipeline uses a layered architecture where each layer communicates
only via Pydantic schemas from `src/schemas.py`.

## Layers (top to bottom)

```
CLI / run_daily.py
    ↓
src/main.py (pipeline orchestrator)
    ↓
account_layer    → AccountSnapshot
data_layer       → MarketSnapshot, NewsEvent, FilingEvent, SocialEvent
discovery_layer  → CandidateTicker
evidence_layer   → EvidenceItem, EvidenceManifest
reasoning_layer  → AIDebateSignal
risk_layer       → RiskAdjustedTradePlan  [final authority]
    ↓
report_layer     → daily_report.md
notify_layer     → card_payload.json
dashboard_layer  → dashboard.html
observability_layer → metrics.json, health.json
backtest_layer   → decision_journal.jsonl
execute_layer    → paper ledger (never live)
approval_layer   → ApprovalToken (required for any executable plan)
```

## Key principles

- All cross-layer state uses Pydantic models
- Risk layer has FINAL authority over AI suggestions
- MOCK/DEGRADED data always blocks execution
- No reasoning agent can call the broker or external data directly
- All plans have `executable=false` in MVP
