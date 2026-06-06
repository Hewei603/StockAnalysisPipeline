# Development Guide

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -e .
```

## Testing

```bash
pytest -q                   # Fast test run
pytest -v                   # Verbose
pytest --cov=src            # With coverage
```

## Environment variables for testing

```bash
FIXED_NOW=2026-01-15T20:00:00Z  # Pin time for reproducible outputs
RUN_DATE=2026-01-15              # Pin date only
```

## Code structure

- `src/schemas.py` — all Pydantic models (the single source of truth)
- `src/main.py` — pipeline orchestrator
- `src/config.py` — configuration (env vars + YAML)
- `src/core/` — utilities (hashing, paths, redaction, plugin base)
- `src/*_layer/` — each pipeline layer

## Adding a new provider

1. Create `src/data_layer/my_provider.py` implementing the provider interface
2. Register it in `src/data_layer/provider_registry.py`
3. Add tests in `tests/`
4. Add to docs/providers.md

## Adding a new risk rule

1. Add the rule to `src/risk_layer/risk_engine.py`
2. Add the config flag to `src/config.py` and `config/default.yaml`
3. Add tests to `tests/test_enterprise_risk_rules.py`
