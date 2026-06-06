"""Tests for enterprise risk rules."""
from __future__ import annotations

import pytest
from datetime import datetime, timezone
from src.schemas import (
    AccountSnapshot, AIDebateSignal, DataMode, FilingEvent, MarketSnapshot,
    NewsEvent, Position, RiskAdjustedTradePlan, SocialEvent, SourceTrust,
    TickerResearchPacket, TradeAction,
)
from src.risk_layer.risk_engine import apply_risk

_NOW = datetime.now(timezone.utc)


def _make_account(
    account_value=100_000.0, cash=20_000.0, buying_power=50_000.0,
    margin_used=10_000.0, positions=None,
) -> AccountSnapshot:
    return AccountSnapshot(
        account_id="test-account",
        exported_at=_NOW,
        account_value=account_value,
        cash=cash,
        buying_power=buying_power,
        margin_used=margin_used,
        maintenance_margin=None,
        positions=positions or [],
        source_csv_path="test.csv",
        data_mode=DataMode.MOCK,
    )


def _make_signal(
    ticker="TSLA",
    action=TradeAction.BUY,
    confidence=0.85,
    evidence_ids=None,
    data_mode=DataMode.MOCK,
    raw_ai_notional=1000.0,
) -> AIDebateSignal:
    return AIDebateSignal(
        ticker=ticker,
        action=action,
        confidence=confidence,
        time_horizon="2w",
        bull_case=["bull"],
        bear_case=["bear"],
        key_catalysts=["catalyst"],
        invalidation_conditions=["invalid"],
        debate_log=[],
        raw_ai_notional=raw_ai_notional,
        data_mode=data_mode,
        evidence_ids=evidence_ids or ["EVD-TSLA-PRICE-abc"],
    )


def _make_market(ticker="TSLA", last_price=100.0, evidence_ids=None) -> MarketSnapshot:
    return MarketSnapshot(
        ticker=ticker,
        last_price=last_price,
        data_mode=DataMode.MOCK,
        fetched_at=_NOW,
        evidence_ids=evidence_ids or ["EVD-TSLA-PRICE-abc"],
    )


def _make_packet(ticker="TSLA", last_price=100.0) -> TickerResearchPacket:
    return TickerResearchPacket(
        ticker=ticker,
        market_snapshot=_make_market(ticker, last_price=last_price),
        news_events=[],
        social_events=[],
        filing_events=[],
        candidate_reason="test",
        data_quality_score=0.8,
        data_mode=DataMode.MOCK,
        evidence_ids=["EVD-TSLA-PRICE-abc"],
    )


def test_block_short_selling_no_position():
    """SELL on a ticker with no position should be blocked (short selling)."""
    account = _make_account()
    signal = _make_signal(action=TradeAction.SELL)
    plan = apply_risk(signal, account, position=None, source_trust=SourceTrust.MOCK_ONLY)
    assert "BLOCK_SHORT_SELLING" in plan.hard_blocks


def test_block_short_selling_with_position():
    """SELL on a ticker WITH a position should NOT trigger short selling block."""
    account = _make_account()
    pos = Position(ticker="TSLA", quantity=10, market_value=1000.0)
    signal = _make_signal(action=TradeAction.SELL)
    plan = apply_risk(signal, account, position=pos, source_trust=SourceTrust.MOCK_ONLY)
    assert "BLOCK_SHORT_SELLING" not in plan.hard_blocks


def test_block_low_price_stocks():
    """BUY on a stock below MIN_PRICE_FOR_BUY should be blocked."""
    account = _make_account()
    signal = _make_signal(action=TradeAction.BUY, confidence=0.85, evidence_ids=["EVD-TSLA-PRICE-abc"])
    packet = _make_packet(last_price=0.50)  # Below $1.00 threshold
    plan = apply_risk(
        signal, account, source_trust=SourceTrust.MOCK_ONLY, packet=packet
    )
    # Check for low price block
    assert any("BLOCK_LOW_PRICE_STOCKS" in b for b in plan.hard_blocks)


def test_high_margin_usage_reduces_risk():
    """High margin usage (>80%) should add a warning and reduce notional."""
    account = _make_account(
        account_value=100_000.0, margin_used=85_000.0, cash=15_000.0
    )
    signal = _make_signal(action=TradeAction.BUY, confidence=0.85, raw_ai_notional=5000.0)
    plan = apply_risk(signal, account, source_trust=SourceTrust.MOCK_ONLY)
    assert any("HIGH_MARGIN_USAGE" in w for w in plan.risk_warnings)


def test_cash_buffer_requirement():
    """BUY when cash is below minimum buffer should be blocked."""
    account = _make_account(cash=500.0)  # Below default $1000
    signal = _make_signal(action=TradeAction.BUY, confidence=0.85)
    plan = apply_risk(signal, account, source_trust=SourceTrust.MOCK_ONLY)
    assert any("CASH_BUFFER_REQUIREMENT" in b for b in plan.hard_blocks)


def test_max_daily_trade_count():
    """Exceeding daily trade count should block."""
    account = _make_account()
    signal = _make_signal(action=TradeAction.BUY, confidence=0.85)
    plan = apply_risk(signal, account, source_trust=SourceTrust.MOCK_ONLY, daily_trade_count=100)
    assert any("MAX_DAILY_TRADE_COUNT" in b for b in plan.hard_blocks)


def test_earnings_event_risk_reduction():
    """Earnings event in packet should reduce notional."""
    account = _make_account()
    signal = _make_signal(action=TradeAction.BUY, confidence=0.85, raw_ai_notional=2000.0)
    # Create packet with earnings-related news
    news = NewsEvent(
        ticker="TSLA",
        headline="TSLA quarterly earnings report beats expectations",
        summary="Earnings beat",
        source="test",
        published_at=_NOW,
        importance_score=0.9,
        sentiment_score=0.5,
        data_mode=DataMode.MOCK,
        evidence_ids=["EVD-TSLA-NEWS-1"],
    )
    packet = TickerResearchPacket(
        ticker="TSLA",
        market_snapshot=_make_market(),
        news_events=[news],
        social_events=[],
        filing_events=[],
        candidate_reason="earnings",
        data_quality_score=0.8,
        data_mode=DataMode.MOCK,
        evidence_ids=["EVD-TSLA-PRICE-abc", "EVD-TSLA-NEWS-1"],
    )
    # Note: MOCK data will block due to MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING
    # and LOW_CONFIDENCE... but EARNINGS_EVENT_RISK_REDUCTION should be in warnings
    plan = apply_risk(signal, account, source_trust=SourceTrust.MOCK_ONLY, packet=packet)
    assert any("EARNINGS_EVENT_RISK_REDUCTION" in w for w in plan.risk_warnings)


def test_block_leveraged_etf_buy():
    """Buying a leveraged ETF should be blocked."""
    account = _make_account()
    signal = _make_signal(ticker="TQQQ", action=TradeAction.BUY, confidence=0.85)
    plan = apply_risk(signal, account, source_trust=SourceTrust.MOCK_ONLY)
    assert "BLOCK_LEVERAGED_ETF_BUY" in plan.hard_blocks


def test_executable_always_false():
    """Executable must always be False in MVP."""
    account = _make_account()
    signal = _make_signal()
    plan = apply_risk(signal, account)
    assert plan.executable is False
