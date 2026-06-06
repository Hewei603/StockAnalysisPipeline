"""Tests for SEC EDGAR provider (offline — no real network calls)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from unittest.mock import MagicMock, patch

import pytest

from src.data_layer.sec_provider import SecEdgarProvider
from src.schemas import DataMode, FilingEvent


# ── Fixtures ──────────────────────────────────────────────────────────────────

FAKE_COMPANY_TICKERS = json.dumps({
    "0": {"cik_str": 1318605, "ticker": "TSLA", "title": "Tesla Inc"},
    "1": {"cik_str": 1045810, "ticker": "NVDA", "title": "NVIDIA Corp"},
})

FAKE_SUBMISSIONS = json.dumps({
    "filings": {
        "recent": {
            "form": ["10-K", "10-Q", "8-K"],
            "filingDate": ["2026-01-15", "2025-10-15", "2025-08-01"],
            "accessionNumber": [
                "0001318605-26-000001",
                "0001318605-25-000002",
                "0001318605-25-000003",
            ],
            "primaryDocument": [
                "tsla-20251231.htm",
                "tsla-20250930.htm",
                "tsla-8k-20250801.htm",
            ],
        }
    }
})


@pytest.fixture
def provider(tmp_path):
    p = SecEdgarProvider.__new__(SecEdgarProvider)
    from src.data_layer.cache import FileCache
    p._cache = FileCache(tmp_path / "sec", ttl_seconds=86400)
    p._cik_map = None
    p._last_request_time = 0.0
    p._user_agent = "TestAgent test@example.com"
    p.tickers_served = []
    p.error_message = None
    p._status = "ok"
    return p


def _patch_fetch(provider, url_responses: dict[str, str]):
    """Monkeypatch _fetch to return predefined responses without network."""
    original_fetch = provider._fetch

    def fake_fetch(url: str, cache_key: str):
        for pattern, response in url_responses.items():
            if pattern in url or pattern in cache_key:
                return response, False
        return None, False

    provider._fetch = fake_fetch
    return provider


# ── CIK lookup tests ──────────────────────────────────────────────────────────

def test_get_cik_returns_correct_int(provider):
    _patch_fetch(provider, {"company_tickers": FAKE_COMPANY_TICKERS})
    cik = provider._get_cik("TSLA")
    assert cik == 1318605


def test_get_cik_unknown_ticker_returns_none(provider):
    _patch_fetch(provider, {"company_tickers": FAKE_COMPANY_TICKERS})
    cik = provider._get_cik("UNKNOWN_TICKER_XYZ")
    assert cik is None


def test_get_cik_case_insensitive(provider):
    _patch_fetch(provider, {"company_tickers": FAKE_COMPANY_TICKERS})
    assert provider._get_cik("tsla") == provider._get_cik("TSLA")


# ── Filing fetch tests ────────────────────────────────────────────────────────

def test_get_filing_events_known_ticker(provider):
    _patch_fetch(provider, {
        "company_tickers": FAKE_COMPANY_TICKERS,
        "submissions": FAKE_SUBMISSIONS,
    })
    events = provider.get_filing_events("TSLA")
    assert len(events) > 0
    assert all(isinstance(e, FilingEvent) for e in events)


def test_get_filing_events_form_types(provider):
    _patch_fetch(provider, {
        "company_tickers": FAKE_COMPANY_TICKERS,
        "submissions": FAKE_SUBMISSIONS,
    })
    events = provider.get_filing_events("TSLA")
    forms = {e.form_type for e in events}
    assert "10-K" in forms or "10-Q" in forms or "8-K" in forms


def test_get_filing_events_data_mode_live(provider):
    _patch_fetch(provider, {
        "company_tickers": FAKE_COMPANY_TICKERS,
        "submissions": FAKE_SUBMISSIONS,
    })
    events = provider.get_filing_events("TSLA")
    for e in events:
        assert e.data_mode == DataMode.LIVE


def test_get_filing_events_unknown_ticker_returns_degraded(provider):
    _patch_fetch(provider, {"company_tickers": FAKE_COMPANY_TICKERS})
    events = provider.get_filing_events("UNKNOWN_XYZ")
    assert len(events) == 1
    assert events[0].data_mode == DataMode.DEGRADED


def test_get_filing_events_network_error_returns_degraded(provider):
    _patch_fetch(provider, {})  # all fetches return None → network error
    events = provider.get_filing_events("TSLA")
    assert len(events) == 1
    assert events[0].data_mode == DataMode.DEGRADED


def test_get_filing_events_summary_format(provider):
    _patch_fetch(provider, {
        "company_tickers": FAKE_COMPANY_TICKERS,
        "submissions": FAKE_SUBMISSIONS,
    })
    events = provider.get_filing_events("TSLA")
    for e in events:
        assert "SEC filing" in e.summary
        assert e.form_type in e.summary


def test_get_filing_events_ticker_uppercase(provider):
    _patch_fetch(provider, {
        "company_tickers": FAKE_COMPANY_TICKERS,
        "submissions": FAKE_SUBMISSIONS,
    })
    events = provider.get_filing_events("tsla")
    assert all(e.ticker == "TSLA" for e in events)


# ── Non-price interface stubs ─────────────────────────────────────────────────

def test_get_market_snapshot_raises(provider):
    with pytest.raises(NotImplementedError):
        provider.get_market_snapshot("TSLA")


def test_get_news_events_returns_empty(provider):
    assert provider.get_news_events("TSLA") == []


def test_get_social_events_returns_empty(provider):
    assert provider.get_social_events("TSLA") == []


# ── Health report ─────────────────────────────────────────────────────────────

def test_health_report_ok_by_default(provider):
    report = provider.health_report(["TSLA"])
    assert report.status == "ok"


def test_health_report_provider_name(provider):
    report = provider.health_report(["TSLA"])
    assert report.provider_name == "SecEdgarProvider"


def test_health_report_source_trust_high(provider):
    from src.schemas import SourceTrust
    report = provider.health_report(["TSLA"])
    assert report.source_trust == SourceTrust.HIGH
