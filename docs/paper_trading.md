# Paper Trading

Paper trading simulates order execution without real broker connections.

## Enabling paper trading

```bash
PAPER_TRADING_ENABLED=true
```

## LocalPaperBrokerAdapter

`src/execute_layer/local_paper_broker.py`:
- Writes simulated receipts to `data/paper_trading/ledger.jsonl`
- All receipts are marked `simulated: true`
- Requires approval token if `PAPER_ORDER_REQUIRES_APPROVAL=true` (default)
- Never calls external APIs

## Approval tokens

If `PAPER_ORDER_REQUIRES_APPROVAL=true`, you must generate an approval token
via the approval service before submitting a paper order.

Set `APPROVAL_SECRET` in your environment for secure token signing.
If not set, an ephemeral dev secret is generated (with a loud warning).

## Safety

Even with paper trading enabled:
- All plans have `executable=false`
- No real orders are ever placed
- The ledger is for simulation and audit only
