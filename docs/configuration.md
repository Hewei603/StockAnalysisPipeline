# Configuration

Configuration precedence (highest to lowest):
1. CLI arguments
2. Environment variables
3. .env file
4. config/local.yaml (if exists)
5. config/default.yaml
6. Safe defaults

## Key settings

| Variable | Default | Description |
|---|---|---|
| REPORT_ONLY | true | Report-only mode |
| LIVE_TRADING_ENABLED | false | Must stay false in MVP |
| PAPER_TRADING_ENABLED | false | Enable paper trading simulation |
| REAL_DATA_ENABLED | false | Enable real data providers |
| SEC_PROVIDER_ENABLED | false | Enable SEC EDGAR provider |
| YFINANCE_PROVIDER_ENABLED | false | Enable yfinance provider |
| WATCHLIST | TSLA,NVDA,AAPL,MSFT,SPY,QQQ | Tickers to analyze |
| NOTIFICATIONS_ENABLED | false | Enable notifications |
| NOTIFICATION_DRY_RUN | true | Dry-run mode (write to disk) |
| APPROVAL_SECRET | (ephemeral) | HMAC secret for approval tokens |

## Secrets

Never put secrets in code or config files. Use environment variables or .env:

```bash
cp .env.example .env
# Edit .env with your secrets
```

See `.env.example` for all available variables.
