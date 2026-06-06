"""Tests for candidate builder."""
from __future__ import annotations

from datetime import datetime, timezone

from src.account_layer.csv_parser import parse_account_csv
from src.data_layer.mock_provider import MockDataProvider
from src.discovery_layer.candidate_builder import build_candidates
from src.schemas import AccountSnapshot, DataMode, Position


def _make_account(tickers: list[str]) -> AccountSnapshot:
    positions = [
        Position(ticker=t, quantity=10, market_value=1000)
        for t in tickers
    ]
    return AccountSnapshot(
        account_id="TEST-001",
        exported_at=datetime.now(timezone.utc),
        account_value=100_000,
        cash=20_000,
        buying_power=50_000,
        margin_used=10_000,
        positions=positions,
        source_csv_path="test.csv",
        data_mode=DataMode.MOCK,
    )


def test_holdings_always_included():
    account = _make_account(["TSLA", "NVDA"])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    tickers = {c.ticker for c in candidates}
    assert "TSLA" in tickers
    assert "NVDA" in tickers


def test_watchlist_included():
    account = _make_account([])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    tickers = {c.ticker for c in candidates}
    # WATCHLIST default includes TSLA, NVDA, etc.
    assert len(tickers) > 0


def test_deduplication():
    # TSLA is both in holdings and watchlist
    account = _make_account(["TSLA"])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    tsla_candidates = [c for c in candidates if c.ticker == "TSLA"]
    assert len(tsla_candidates) == 1


def test_already_held_flag():
    account = _make_account(["AAPL"])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    aapl = next(c for c in candidates if c.ticker == "AAPL")
    assert aapl.already_held is True


def test_max_candidates_respected():
    from src.config import config
    account = _make_account(["TSLA", "NVDA"])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    analyzed = [c for c in candidates if c.should_analyze]
    assert len(analyzed) <= config.MAX_CANDIDATES


def test_event_score_non_negative():
    account = _make_account([])
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    for c in candidates:
        assert c.event_score >= 0.0
