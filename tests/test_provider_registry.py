"""Tests for provider registry."""
from __future__ import annotations

import pytest

from src.data_layer.mock_provider import MockDataProvider
from src.data_layer.provider_registry import ProviderBundle, build_provider_bundle
from src.schemas import DataMode


def test_default_bundle_is_mock_only(monkeypatch):
    """With REAL_DATA_ENABLED=false (default), only mock provider used."""
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    bundle = build_provider_bundle(["TSLA", "NVDA"])
    assert isinstance(bundle.price_provider, MockDataProvider)
    assert isinstance(bundle.filing_provider, MockDataProvider)
    assert isinstance(bundle.news_social_provider, MockDataProvider)


def test_default_bundle_health_is_mock(monkeypatch):
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    bundle = build_provider_bundle(["TSLA"])
    assert len(bundle.health) >= 1
    assert bundle.health[0].data_mode == DataMode.MOCK


def test_provider_names_no_duplicates(monkeypatch):
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    bundle = build_provider_bundle(["TSLA"])
    names = bundle.provider_names
    assert len(names) == len(set(names)), "Duplicate provider names"


def test_provider_names_contains_mock(monkeypatch):
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    bundle = build_provider_bundle(["TSLA"])
    assert any("Mock" in n for n in bundle.provider_names)


def test_real_data_disabled_never_imports_yfinance(monkeypatch):
    """REAL_DATA_ENABLED=false must not cause yfinance import."""
    import sys
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    build_provider_bundle(["TSLA"])
    assert "yfinance" not in sys.modules


def test_bundle_health_tickers_served(monkeypatch):
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    tickers = ["TSLA", "NVDA", "AAPL"]
    bundle = build_provider_bundle(tickers)
    served = set(bundle.health[0].tickers_served)
    for t in tickers:
        assert t in served


def test_bundle_health_status_ok(monkeypatch):
    import src.data_layer.provider_registry as reg
    monkeypatch.setattr(reg.config, "REAL_DATA_ENABLED", False)
    bundle = build_provider_bundle(["TSLA"])
    assert bundle.health[0].status == "ok"
