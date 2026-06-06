# CLAUDE.md

## Project

This project is `Cyborg-Quant-Pipeline`.

It is a local-first AI quant research and margin-account risk-control assistant for US stocks.

The MVP goal is NOT live trading. The MVP goal is an end-to-end post-market research/risk report pipeline using mock/offline data, strict Pydantic contracts, TradingAgents-style debate, asymmetric risk control, and notification payload generation.

## Hard safety rules

1. NEVER place live trades in MVP.
2. NEVER access real broker credentials in MVP.
3. NEVER call moomoo/futu live trading APIs in MVP.
4. NEVER commit secrets, tokens, cookies, API keys, account numbers, or private credentials.
5. If data is MOCK or DEGRADED, the final risk-adjusted action must be NO_TRADE or WATCH.
6. In MVP, all generated trade plans must have executable=false.
7. Human approval is always required for any future executable trade.
8. Real trading code may only be added later behind explicit config flags and tests.

## External repositories

The project already contains:

- external/OpenClaw/
- external/TradingAgents/

These directories are READ-ONLY reference codebases.

Rules:

1. Do not modify anything under external/OpenClaw/.
2. Do not modify anything under external/TradingAgents/.
3. Do not vendor-copy large chunks from external repos into src/.
4. If useful logic is found in external repos, create adapters/wrappers under src/.
5. Use external/OpenClaw mainly as reference for notification/channel/gateway ideas.
6. Use external/TradingAgents mainly as reference for multi-agent debate/reasoning ideas.
7. If direct imports are fragile or dependency-heavy, create safe stubs and document why.

## Architecture rules

1. All cross-layer communication must use Pydantic models from src/schemas.py.
2. Do not pass raw complex state between layers.
3. Do not let reasoning agents call the broker, network, shell, or external data sources directly.
4. The risk layer has final authority over AI suggestions.
5. Mock/degraded data must never lead to executable trading.
6. Every module should be small, testable, and replaceable.

## Preferred implementation style

- Python 3.11+
- Pydantic v2
- pytest
- python-dotenv
- pandas
- Minimal dependencies only
- Deterministic mock data
- Clear comments only where logic matters
- No hidden network calls
- No live API calls

## Required verification commands

After implementation, run:

```bash
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv
pytest -q