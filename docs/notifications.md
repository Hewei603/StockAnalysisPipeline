# Notifications

Notifications are disabled and in dry-run mode by default.

## Adapters

- `GenericWebhookAdapter` — POSTs JSON to any webhook URL
- `FeishuCardAdapter` — Feishu interactive card format

## Dry-run mode (default)

In dry-run mode, payloads are written to disk instead of sent.
Webhook URLs are never logged in plain text.

## Enabling notifications

```bash
NOTIFICATIONS_ENABLED=true
NOTIFICATION_DRY_RUN=false  # Live mode
GENERIC_WEBHOOK_URL=https://...  # Your webhook URL
```

Or for Feishu:
```bash
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/...
```

## Security

- Webhook URLs are treated as secrets — redacted in logs and config summaries
- Failed sends are logged and do not crash the pipeline
