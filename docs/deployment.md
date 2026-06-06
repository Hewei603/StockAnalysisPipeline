# Deployment

## Local development

```bash
pip install -r requirements.txt
python run_daily.py --account-csv data/sample_account/sample_margin_account.csv
```

## Docker

```bash
docker build -t cyborg-quant-pipeline .
docker run -v $(pwd)/data:/app/data cyborg-quant-pipeline
```

## Environment variables

Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

Never commit `.env` to version control.

## CI/CD

See `.github/workflows/ci.yml` for the CI pipeline.

## Data directories

- `data/cache/` — provider response cache
- `data/outputs/` — run outputs (reports, dashboards, manifests)
- `data/logs/` — run logs
- `data/manifests/` — external repo manifest
- `data/paper_trading/` — paper trading ledger
