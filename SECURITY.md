# Security Policy

## Responsible Disclosure

If you discover a security vulnerability, please do NOT open a public GitHub issue.
Instead, contact the maintainers directly.

## Secrets Policy

**NEVER commit the following to this repository:**
- API keys (OpenAI, Anthropic, financial data providers)
- Broker credentials (moomoo, futu, or any brokerage)
- Webhook URLs (Feishu, Slack, generic webhooks)
- Approval secrets (APPROVAL_SECRET)
- Account numbers or personal financial data
- .env files with real credentials

Use `.env.example` as a template and keep `.env` in `.gitignore`.

## Trading Safety

This project is designed for research and reporting only:
- All generated trade plans have `executable=false`
- Live trading is disabled by default (LIVE_TRADING_ENABLED=false)
- MOCK or DEGRADED data always results in NO_TRADE or WATCH
- Human approval is required before any future executable trade

Real trading features may only be added later behind explicit config flags
and comprehensive tests.

## Dependencies

Keep dependencies minimal and up to date. Report any known vulnerable
dependency versions via responsible disclosure.
