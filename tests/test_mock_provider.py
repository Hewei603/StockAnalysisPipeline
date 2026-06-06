"""Tests for mock data provider."""
from __future__ import annotations

from src.data_layer.mock_provider import MockDataProvider
from src.schemas import DataMode, FilingEvent, MarketSnapshot, NewsEvent, SocialEvent


def _provider():
    return MockDataProvider()


def test_known_ticker_market_snapshot():
    p = _provider()
    snap = p.get_market_snapshot("TSLA")
    assert isinstance(snap, MarketSnapshot)
    assert snap.ticker == "TSLA"
    assert snap.last_price > 0
    assert snap.data_mode == DataMode.MOCK


def test_known_ticker_news():
    p = _provider()
    news = p.get_news_events("NVDA")
    assert len(news) >= 1
    for n in news:
        assert isinstance(n, NewsEvent)
        assert n.data_mode == DataMode.MOCK
        assert 0.0 <= n.importance_score <= 1.0
        assert -1.0 <= n.sentiment_score <= 1.0


def test_known_ticker_social():
    p = _provider()
    social = p.get_social_events("AAPL")
    assert len(social) >= 1
    for s in social:
        assert isinstance(s, SocialEvent)
        assert s.data_mode == DataMode.MOCK


def test_known_ticker_filings():
    p = _provider()
    filings = p.get_filing_events("TSLA")
    assert len(filings) >= 1
    for f in filings:
        assert isinstance(f, FilingEvent)
        assert f.data_mode == DataMode.MOCK


def test_unknown_ticker_returns_fallback():
    p = _provider()
    snap = p.get_market_snapshot("UNKNWN")
    assert snap.ticker == "UNKNWN"
    assert snap.data_mode == DataMode.MOCK
    assert snap.last_price > 0


def test_unknown_ticker_news_fallback():
    p = _provider()
    news = p.get_news_events("XYZABC")
    assert len(news) >= 1
    assert news[0].data_mode == DataMode.MOCK


def test_all_known_tickers():
    p = _provider()
    for ticker in ["TSLA", "NVDA", "AAPL", "MSFT", "SPY", "QQQ"]:
        snap = p.get_market_snapshot(ticker)
        assert snap.ticker == ticker
        assert snap.data_mode == DataMode.MOCK


def test_ticker_uppercased_in_output():
    p = _provider()
    snap = p.get_market_snapshot("tsla")
    assert snap.ticker == "TSLA"
