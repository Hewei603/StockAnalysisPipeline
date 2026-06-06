# Contributing to Cyborg-Quant-Pipeline

## Setup

```bash
git clone <repo>
cd Cyborg-Quant-Pipeline
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -e .
```

## Running tests

```bash
pytest -q
```

## Running the demo

```bash
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv
# or
cyborg-quant demo
```

## Coding standards

- Python 3.11+ only
- Pydantic v2 for all data contracts
- No live API calls in tests
- All cross-layer communication via schemas.py models
- No secrets in code or test fixtures
- Tests must be deterministic (use FIXED_NOW env var for time)

## Safety rules

See CLAUDE.md for complete safety rules. Key points:
1. NEVER place live trades — all plans must have `executable=false`
2. NEVER access real broker credentials
3. NEVER commit secrets, API keys, tokens, or webhooks
4. External repos under `external/` are READ-ONLY — never modify them
5. Mock/degraded data must always result in NO_TRADE or WATCH

## Pull requests

- One feature per PR
- Tests required for new behavior
- Update CHANGELOG.md
- Do not modify external/ directory
