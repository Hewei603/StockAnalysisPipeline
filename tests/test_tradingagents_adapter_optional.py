"""Tests for TradingAgentsAdapter graceful degradation."""
from __future__ import annotations


def test_tradingagents_adapter_falls_back_to_mock():
    """TradingAgentsAdapter should use MockDebateAdapter by default."""
    from src.reasoning_layer.tradingagents_adapter import TradingAgentsAdapter
    from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
    adapter = TradingAgentsAdapter()
    assert isinstance(adapter._delegate, MockDebateAdapter)


def test_tradingagents_adapter_works_without_tradingagents_package():
    """Should work even if tradingagents package is not installed."""
    import sys
    # Mock absence of tradingagents
    import unittest.mock as mock
    with mock.patch("importlib.util.find_spec", return_value=None):
        from importlib import reload
        import src.reasoning_layer.tradingagents_adapter as ta_mod
        reload(ta_mod)
        adapter = ta_mod.TradingAgentsAdapter()
        assert adapter._delegate is not None


def test_tradingagents_adapter_analyze_returns_signal():
    """TradingAgentsAdapter.analyze() should return a valid AIDebateSignal."""
    from datetime import datetime, timezone
    from src.reasoning_layer.tradingagents_adapter import TradingAgentsAdapter
    from src.schemas import (
        DataMode, MarketSnapshot, TickerResearchPacket,
    )
    adapter = TradingAgentsAdapter()
    now = datetime.now(timezone.utc)
    packet = TickerResearchPacket(
        ticker="TSLA",
        market_snapshot=MarketSnapshot(
            ticker="TSLA", last_price=200.0,
            data_mode=DataMode.MOCK, fetched_at=now,
        ),
        news_events=[],
        social_events=[],
        filing_events=[],
        candidate_reason="test",
        data_quality_score=0.7,
        data_mode=DataMode.MOCK,
        evidence_ids=["EVD-TSLA-PRICE-abc"],
    )
    signal = adapter.analyze(packet)
    assert signal is not None
    assert signal.ticker == "TSLA"


def test_tradingagents_disabled_by_default():
    """TRADINGAGENTS_ENABLED should be False by default."""
    from src.config import config
    assert config.TRADINGAGENTS_ENABLED is False
