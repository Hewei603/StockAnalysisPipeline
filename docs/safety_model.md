# Safety Model

Cyborg-Quant-Pipeline enforces multiple layers of safety.

## Hard safety rules

1. `executable=false` on ALL trade plans — enforced in `apply_risk()`
2. `LIVE_TRADING_ENABLED=false` by default
3. MOCK/DEGRADED data → forced NO_TRADE or WATCH
4. No reasoning agent may call broker, network, or shell
5. External repos under `external/` are READ-ONLY
6. No secrets committed to version control

## Risk engine rules

The risk engine (`src/risk_layer/risk_engine.py`) applies these rules:

- MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING
- NO_EVIDENCE_CHAIN (blocks aggressive actions)
- STALE_OR_EXPIRED_CACHE
- RESEARCH_ONLY_PRICE_NOT_EXECUTABLE
- MARGIN_USAGE_TOO_HIGH
- LOW_CONFIDENCE_FOR_RISK_INCREASE
- BLOCK_SHORT_SELLING
- BLOCK_LOW_PRICE_STOCKS
- BLOCK_LEVERAGED_ETF_BUY
- MAX_DAILY_TRADE_COUNT
- CASH_BUFFER_REQUIREMENT
- EARNINGS_EVENT_RISK_REDUCTION
- HIGH_MARGIN_USAGE_REDUCES_RISK

## Approval layer

Any future executable trade requires a HMAC-signed approval token.
Tokens expire, can only be used once, and must match the original order intent.
