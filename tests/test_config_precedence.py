"""Tests for config loading precedence, validation, and redaction."""
from __future__ import annotations

import os
import pytest


def test_config_loads_safely():
    from src.config import config
    assert config.REPORT_ONLY is True
    assert config.LIVE_TRADING_ENABLED is False
    assert config.PAPER_TRADING_ENABLED is False


def test_config_safe_dict_no_secrets():
    from src.config import config
    d = config.as_safe_dict()
    # Should not contain webhook or secret keys
    for k in d:
        assert "secret" not in k.lower()
        assert "webhook" not in k.lower()


def test_validate_config_default_no_errors():
    from src.config import config, validate_config
    errors = validate_config(config)
    assert errors == []


def test_validate_config_live_trading_error(monkeypatch):
    from src.config import Config, validate_config
    cfg = Config()
    cfg.LIVE_TRADING_ENABLED = True
    errors = validate_config(cfg)
    assert len(errors) > 0
    assert any("LIVE_TRADING_ENABLED" in e for e in errors)


def test_sanitized_config_summary_redacts_secrets(monkeypatch):
    monkeypatch.setenv("APPROVAL_SECRET", "supersecret123")
    monkeypatch.setenv("GENERIC_WEBHOOK_URL", "https://webhook.example.com/hook")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    summary = cfg_mod.sanitized_config_summary(cfg_mod.Config())
    # Secrets should be redacted
    for v in summary.values():
        if isinstance(v, str):
            assert "supersecret123" not in v
            assert "https://webhook.example.com/hook" not in v


def test_config_watchlist_default():
    from src.config import config
    assert "TSLA" in config.WATCHLIST
    assert "NVDA" in config.WATCHLIST


def test_config_risk_defaults():
    from src.config import config
    assert config.BLOCK_SHORT_SELLING is True
    assert config.BLOCK_OPTIONS is True
    assert config.BLOCK_LEVERAGED_ETF_BUY is True
    assert config.BLOCK_LOW_PRICE_STOCKS is True
    assert config.MIN_PRICE_FOR_BUY == 1.00


def test_config_env_override(monkeypatch):
    monkeypatch.setenv("MAX_CANDIDATES", "5")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    assert cfg_mod.Config().MAX_CANDIDATES == 5
