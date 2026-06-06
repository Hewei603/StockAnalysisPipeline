# Data Providers

## Provider types

| Provider | Class | Data Mode | Trust Level | Network |
|---|---|---|---|---|
| MockDataProvider | MockDataProvider | MOCK | MOCK_ONLY | No |
| yfinance | YFinanceProvider | LIVE/CACHED | RESEARCH_ONLY | Yes |
| SEC EDGAR | SECProvider | LIVE/CACHED | HIGH | Yes |

## Enabling real providers

```bash
# Enable yfinance
YFINANCE_PROVIDER_ENABLED=true REAL_DATA_ENABLED=true python run_daily.py ...

# Enable SEC EDGAR
SEC_PROVIDER_ENABLED=true REAL_DATA_ENABLED=true python run_daily.py ...
```

## Provider trust levels

- `MOCK_ONLY`: Deterministic mock data. Cannot drive executable trades.
- `RESEARCH_ONLY`: yfinance. Can inform research but not executable trades.
- `HIGH`: SEC EDGAR. Authoritative primary source.

## Cache

Providers cache their responses to `data/cache/`. TTL is configurable:
- `SEC_CACHE_TTL_SECONDS` (default: 86400 = 24h)
- `YFINANCE_CACHE_TTL_SECONDS` (default: 900 = 15min)
