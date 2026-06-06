"""Tests for yfinance provider (offline — yfinance not required to be installed)."""
from __future__ import annotations

from src.data_layer.yfinance_provider import YFinancePriceProvider
from src.schemas import DataMode, SourceTrust


def test_provider_degrades_gracefully_when_yfinance_missing(monkeypatch):
    """If yfinance is not installed, provider should return DEGRADED snapshot."""
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    p = YFinancePriceProvider()
    assert p._status == "degraded"


def test_degraded_snapshot_data_mode(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    snap = p.get_market_snapshot("TSLA")
    assert snap.data_mode == DataMode.DEGRADED


def test_degraded_snapshot_has_positive_price(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    snap = p.get_market_snapshot("TSLA")
    assert snap.last_price > 0  # must satisfy Pydantic validator


def test_degraded_snapshot_ticker_uppercase(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    snap = p.get_market_snapshot("tsla")
    assert snap.ticker == "TSLA"


def test_news_events_returns_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    assert p.get_news_events("TSLA") == []


def test_filing_events_returns_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    assert p.get_filing_events("TSLA") == []


def test_health_report_source_trust_research_only(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    report = p.health_report(["TSLA"])
    assert report.source_trust == SourceTrust.RESEARCH_ONLY


def test_health_report_provider_name(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.data_layer.yfinance_provider._yfinance_available", lambda: False
    )
    monkeypatch.setattr("src.data_layer.yfinance_provider.config.DATA_CACHE_DIR", str(tmp_path))
    p = YFinancePriceProvider()
    report = p.health_report(["TSLA"])
    assert report.provider_name == "YFinancePriceProvider"


def test_yfinance_not_imported_as_side_effect():
    """Importing yfinance_provider module must not import yfinance itself."""
    import sys
    import importlib
    # Re-check: the module was already imported above but yfinance should still be absent
    assert "yfinance" not in sys.modules, (
        "yfinance was imported as a side-effect of importing yfinance_provider. "
        "It must remain lazy."
    )
