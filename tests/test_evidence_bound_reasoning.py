"""Tests for EvidenceBoundAdapter."""
from __future__ import annotations

import pytest
from datetime import datetime, timezone
from src.schemas import (
    AIDebateSignal, DataMode, TickerResearchPacket, TradeAction,
    MarketSnapshot, NewsEvent, SocialEvent, FilingEvent,
)
from src.reasoning_layer.evidence_bound_adapter import EvidenceBoundAdapter
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter


_NOW = datetime.now(timezone.utc)


def _make_market(ticker: str, evidence_ids=None) -> MarketSnapshot:
    return MarketSnapshot(
        ticker=ticker,
        last_price=100.0,
        data_mode=DataMode.MOCK,
        fetched_at=_NOW,
        evidence_ids=evidence_ids or [],
    )


def _make_packet(ticker: str, evidence_ids=None) -> TickerResearchPacket:
    return TickerResearchPacket(
        ticker=ticker,
        market_snapshot=_make_market(ticker, evidence_ids or []),
        news_events=[],
        social_events=[],
        filing_events=[],
        candidate_reason="test",
        data_quality_score=0.8,
        data_mode=DataMode.MOCK,
        evidence_ids=evidence_ids or [],
    )


def test_evidence_bound_forces_no_trade_without_evidence():
    adapter = EvidenceBoundAdapter(MockDebateAdapter())
    packet = _make_packet("TSLA", evidence_ids=[])
    signal = adapter.analyze(packet)
    assert signal.action == TradeAction.NO_TRADE
    assert signal.confidence == 0.0


def test_evidence_bound_passes_through_with_evidence():
    adapter = EvidenceBoundAdapter(MockDebateAdapter())
    packet = _make_packet("TSLA", evidence_ids=["EVD-TSLA-PRICE-abc123"])
    signal = adapter.analyze(packet)
    # With evidence, should pass through (may be any action)
    assert signal.action != TradeAction.NO_TRADE or signal.confidence == 0.0
    # But it shouldn't force NO_TRADE just for having evidence
    assert isinstance(signal.action, TradeAction)


def test_evidence_bound_filters_unknown_evidence_ids():
    adapter = EvidenceBoundAdapter(MockDebateAdapter())
    packet = _make_packet("TSLA", evidence_ids=["EVD-TSLA-PRICE-abc123"])
    signal = adapter.analyze(packet)
    # All signal evidence_ids should be subset of packet evidence_ids
    packet_evd = set(packet.evidence_ids)
    for eid in signal.evidence_ids:
        assert eid in packet_evd


def test_evidence_bound_falls_back_on_inner_failure():
    class FailingAdapter(MockDebateAdapter):
        def analyze(self, packet):
            raise RuntimeError("Simulated failure")

    adapter = EvidenceBoundAdapter(FailingAdapter())
    packet = _make_packet("TSLA", evidence_ids=["EVD-TSLA-PRICE-abc123"])
    # Should fall back to MockDebateAdapter, not raise
    signal = adapter.analyze(packet)
    assert signal is not None
    assert signal.ticker == "TSLA"
