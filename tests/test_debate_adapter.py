"""Tests for debate adapters."""
from __future__ import annotations

from datetime import datetime, timezone

from src.data_layer.mock_provider import MockDataProvider
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.reasoning_layer.tradingagents_adapter import TradingAgentsAdapter
from src.schemas import (
    AIDebateSignal,
    DataMode,
    TickerResearchPacket,
)

_PROVIDER = MockDataProvider()
_NOW = datetime.now(timezone.utc)


def _make_packet(ticker: str) -> TickerResearchPacket:
    return TickerResearchPacket(
        ticker=ticker,
        account_position=None,
        market_snapshot=_PROVIDER.get_market_snapshot(ticker),
        news_events=_PROVIDER.get_news_events(ticker),
        social_events=_PROVIDER.get_social_events(ticker),
        filing_events=_PROVIDER.get_filing_events(ticker),
        candidate_reason="test",
        data_quality_score=0.75,
        data_mode=DataMode.MOCK,
    )


def test_mock_adapter_returns_signal():
    adapter = MockDebateAdapter()
    packet = _make_packet("TSLA")
    signal = adapter.analyze(packet)
    assert isinstance(signal, AIDebateSignal)
    assert signal.ticker == "TSLA"


def test_debate_log_has_exactly_2_rounds():
    adapter = MockDebateAdapter()
    for ticker in ["TSLA", "NVDA", "AAPL"]:
        signal = adapter.analyze(_make_packet(ticker))
        assert len(signal.debate_log) == 2


def test_confidence_in_bounds():
    adapter = MockDebateAdapter()
    for ticker in ["TSLA", "NVDA", "AAPL", "MSFT", "SPY", "QQQ"]:
        signal = adapter.analyze(_make_packet(ticker))
        assert 0.0 <= signal.confidence <= 1.0


def test_notional_non_negative():
    adapter = MockDebateAdapter()
    signal = adapter.analyze(_make_packet("NVDA"))
    assert signal.raw_ai_notional >= 0.0


def test_data_mode_is_mock():
    adapter = MockDebateAdapter()
    signal = adapter.analyze(_make_packet("AAPL"))
    assert signal.data_mode == DataMode.MOCK


def test_bull_bear_cases_non_empty():
    adapter = MockDebateAdapter()
    signal = adapter.analyze(_make_packet("TSLA"))
    assert len(signal.bull_case) >= 1
    assert len(signal.bear_case) >= 1


def test_tradingagents_adapter_falls_back():
    adapter = TradingAgentsAdapter()
    signal = adapter.analyze(_make_packet("NVDA"))
    assert isinstance(signal, AIDebateSignal)
    assert signal.ticker == "NVDA"


def test_tradingagents_adapter_confidence_in_bounds():
    adapter = TradingAgentsAdapter()
    signal = adapter.analyze(_make_packet("SPY"))
    assert 0.0 <= signal.confidence <= 1.0
