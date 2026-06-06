# Redacts sensitive values from config dicts and log strings.
import re

SENSITIVE_KEYS = {
    "api_key", "token", "secret", "password", "webhook", "approval_secret",
    "broker", "moomoo", "futu", "openai", "anthropic", "webhook_url",
    "feishu_webhook", "generic_webhook",
}

REDACTED = "***REDACTED***"


def redact_dict(d: dict) -> dict:
    result = {}
    for k, v in d.items():
        if any(s in k.lower() for s in SENSITIVE_KEYS):
            result[k] = REDACTED if v else ""
        elif isinstance(v, dict):
            result[k] = redact_dict(v)
        else:
            result[k] = v
    return result


def redact_str(s: str) -> str:
    patterns = [
        (r'(api[_-]?key\s*[=:]\s*)\S+', r'\1***'),
        (r'(token\s*[=:]\s*)\S+', r'\1***'),
        (r'(secret\s*[=:]\s*)\S+', r'\1***'),
        (r'(password\s*[=:]\s*)\S+', r'\1***'),
        (r'(webhook[_-]?url\s*[=:]\s*)\S+', r'\1***'),
    ]
    for pattern, repl in patterns:
        s = re.sub(pattern, repl, s, flags=re.IGNORECASE)
    return s
