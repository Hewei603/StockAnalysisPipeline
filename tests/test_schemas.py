"""Tests for Pydantic schemas."""
from __future__ import annotations

import pytest
from datetime import datetime, timezone

from src.schemas import (
    AccountSnapshot,
    AIDebateSignal,
    CandidateTicker,
    DataMode,
    DebateRound,
    FilingEvent,
    MarketSnapshot,
    NewsEvent,
    Position,
    RiskAdjustedTradePlan,
    SocialEvent,
    TickerResearchPacket,
    TradeAction,
)

_NOW = datetime.now(timezone.utc)


def test_position_ticker_uppercase():
    p = Position(ticker="tsla", quantity=10, market_value=2000)
    assert p.ticker == "TSLA"


def test_position_negative_quantity_raises():
    with pytest.raises(Exception):
        Position(ticker="TSLA", quantity=-1, market_value=2000)


def test_news_event_importance_bounds():
    with pytest.raises(Exception):
        NewsEvent(
            ticker="TSLA", headline="h", summary="s", source="src",
            published_at=_NOW, importance_score=1.5, sentiment_score=0.0,
            data_mode=DataMode.MOCK,
        )


def test_news_event_sentiment_bounds():
    with pytest.raises(Exception):
        NewsEvent(
            ticker="TSLA", headline="h", summary="s", source="src",
            published_at=_NOW, importance_score=0.5, sentiment_score=2.0,
            data_mode=DataMode.MOCK,
        )


def test_ai_debate_signal_confidence_bounds():
    with pytest.raises(Exception):
        AIDebateSignal(
            ticker="NVDA", action=TradeAction.BUY, confidence=1.5,
            time_horizon="1w", bull_case=[], bear_case=[], key_catalysts=[],
            invalidation_conditions=[], debate_log=[], raw_ai_notional=1000.0,
            data_mode=DataMode.MOCK,
        )


def test_candidate_ticker_uppercase():
    c = CandidateTicker(
        ticker="nvda", reason="watchlist", event_score=0.8,
        liquidity_score=0.9, already_held=False, should_analyze=True,
    )
    assert c.ticker == "NVDA"


def test_risk_adjusted_plan_executable_false():
    plan = RiskAdjustedTradePlan(
        ticker="TSLA",
        original_action=TradeAction.BUY,
        final_action=TradeAction.NO_TRADE,
        original_notional=2000,
        risk_adjusted_notional=0,
        risk_warnings=["MVP_REPORT_ONLY"],
        hard_blocks=["MOCK_DATA"],
        requires_human_approval=True,
        executable=False,
        explanation="test",
    )
    assert plan.executable is False


def test_data_mode_enum_values():
    assert DataMode.MOCK.value == "MOCK"
    assert DataMode.DEGRADED.value == "DEGRADED"
    assert DataMode.LIVE.value == "LIVE"


def test_trade_action_enum_values():
    assert TradeAction.NO_TRADE.value == "NO_TRADE"
    assert TradeAction.WATCH.value == "WATCH"
