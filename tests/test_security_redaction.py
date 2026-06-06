"""Tests for security redaction."""
from __future__ import annotations

import json
import pytest
from pathlib import Path


def test_redact_dict_api_key():
    from src.core.redaction import redact_dict, REDACTED
    d = {"api_key": "sk-supersecret", "name": "test"}
    result = redact_dict(d)
    assert result["api_key"] == REDACTED
    assert result["name"] == "test"


def test_redact_dict_webhook():
    from src.core.redaction import redact_dict, REDACTED
    d = {"generic_webhook": "https://secret.example.com/hook"}
    result = redact_dict(d)
    assert result["generic_webhook"] == REDACTED


def test_redact_dict_nested():
    from src.core.redaction import redact_dict, REDACTED
    d = {"config": {"token": "tok_secret", "safe": "value"}}
    result = redact_dict(d)
    assert result["config"]["token"] == REDACTED
    assert result["config"]["safe"] == "value"


def test_redact_dict_empty_value():
    from src.core.redaction import redact_dict
    d = {"api_key": ""}
    result = redact_dict(d)
    assert result["api_key"] == ""


def test_redact_str_api_key():
    from src.core.redaction import redact_str
    s = "Connecting with api_key=sk-12345abcdef"
    result = redact_str(s)
    assert "sk-12345abcdef" not in result
    assert "api_key" in result


def test_redact_str_token():
    from src.core.redaction import redact_str
    s = "Using token: tok_secret123"
    result = redact_str(s)
    assert "tok_secret123" not in result


def test_config_summary_no_secrets():
    """sanitized_config_summary should not expose secrets."""
    from src.config import config, sanitized_config_summary
    summary = sanitized_config_summary(config)
    summary_str = json.dumps(summary)
    # No real secrets should appear (config should have empty secrets in test)
    for k, v in summary.items():
        if isinstance(v, str) and len(v) > 20:
            # Long strings that look like tokens or keys should be redacted
            assert "sk-" not in v
            assert "tok_" not in v


def test_run_result_output_no_secrets():
    """Pipeline output should not contain secrets."""
    import os
    os.environ.setdefault("FIXED_NOW", "2026-06-05T10:00:00Z")
    csv = str(Path(__file__).parent.parent / "data" / "sample_account" / "sample_margin_account.csv")
    from src.main import run_pipeline
    result = run_pipeline(csv)
    result_json = json.loads(
        (Path(result.report_markdown_path).parent / "daily_run_result.json").read_text(encoding="utf-8")
    )
    result_str = json.dumps(result_json)
    # No sensitive patterns
    assert "sk-" not in result_str
    assert "tok_" not in result_str
