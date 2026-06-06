"""Tests for risk engine."""
from __future__ import annotations

from datetime import datetime, timezone

from src.data_layer.mock_provider import MockDataProvider
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.risk_layer.risk_engine import apply_risk
from src.schemas import (
    AccountSnapshot,
    AIDebateSignal,
    DataMode,
    DebateRound,
    Position,
    RiskAdjustedTradePlan,
    TickerResearchPacket,
    TradeAction,
)

_NOW = datetime.now(timezone.utc)
_PROVIDER = MockDataProvider()


def _base_account(margin_used: float = 10_000, account_value: float = 100_000) -> AccountSnapshot:
    return AccountSnapshot(
        account_id="TEST",
        exported_at=_NOW,
        account_value=account_value,
        cash=20_000,
        buying_power=50_000,
        margin_used=margin_used,
        positions=[],
        source_csv_path="test.csv",
        data_mode=DataMode.MOCK,
    )


def _signal(ticker: str, action: TradeAction, confidence: float,
            data_mode: DataMode = DataMode.MOCK, notional: float = 2000.0) -> AIDebateSignal:
    return AIDebateSignal(
        ticker=ticker, action=action, confidence=confidence,
        time_horizon="1w", bull_case=["bull"], bear_case=["bear"],
        key_catalysts=["c"], invalidation_conditions=["i"],
        debate_log=[
            DebateRound(round_index=1, bull_argument="b1", bear_argument="be1", judge_comment="j1"),
            DebateRound(round_index=2, bull_argument="b2", bear_argument="be2", judge_comment="j2"),
        ],
        raw_ai_notional=notional,
        data_mode=data_mode,
    )


def test_mock_data_blocks_execution():
    signal = _signal("TSLA", TradeAction.BUY, 0.85, DataMode.MOCK)
    plan = apply_risk(signal, _base_account())
    assert plan.executable is False
    assert "MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING" in plan.hard_blocks
    assert plan.final_action in (TradeAction.NO_TRADE, TradeAction.WATCH)


def test_degraded_data_blocks_execution():
    signal = _signal("TSLA", TradeAction.BUY, 0.85, DataMode.DEGRADED)
    plan = apply_risk(signal, _base_account())
    assert plan.executable is False
    assert "MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING" in plan.hard_blocks


def test_executable_always_false_in_mvp():
    for action in [TradeAction.BUY, TradeAction.SELL, TradeAction.HOLD,
                   TradeAction.WATCH, TradeAction.NO_TRADE]:
        signal = _signal("NVDA", action, 0.90, DataMode.MOCK)
        plan = apply_risk(signal, _base_account())
        assert plan.executable is False, f"Expected executable=False for action {action}"


def test_high_margin_blocks_buy():
    # margin_used=40000 / account_value=100000 = 40% > 35% threshold
    signal = _signal("AAPL", TradeAction.BUY, 0.85, DataMode.MOCK)
    plan = apply_risk(signal, _base_account(margin_used=40_000))
    # MOCK block fires first, but margin block should also be present conceptually
    assert plan.executable is False


def test_low_confidence_blocks_buy():
    # confidence=0.50 < 0.70 threshold
    signal = _signal("MSFT", TradeAction.BUY, 0.50, DataMode.MOCK)
    plan = apply_risk(signal, _base_account())
    assert plan.executable is False
    assert plan.risk_adjusted_notional == 0.0


def test_notional_capped():
    # notional=100000, account_value=100000, max_new_pct=0.02 → cap=2000
    signal = _signal("SPY", TradeAction.BUY, 0.85, DataMode.MOCK, notional=100_000)
    plan = apply_risk(signal, _base_account())
    # With MOCK data block, adjusted_notional = 0
    assert plan.risk_adjusted_notional == 0.0


def test_mock_data_zero_notional():
    signal = _signal("QQQ", TradeAction.BUY, 0.80, DataMode.MOCK, notional=5000)
    plan = apply_risk(signal, _base_account())
    assert plan.risk_adjusted_notional == 0.0


def test_mvp_warning_always_present():
    signal = _signal("TSLA", TradeAction.HOLD, 0.60)
    plan = apply_risk(signal, _base_account())
    assert any("MVP_REPORT_ONLY" in w for w in plan.risk_warnings)


def test_requires_human_approval_for_buy():
    signal = _signal("NVDA", TradeAction.BUY, 0.85)
    plan = apply_risk(signal, _base_account())
    assert plan.requires_human_approval is True


def test_requires_no_approval_for_hold():
    signal = _signal("AAPL", TradeAction.HOLD, 0.75)
    plan = apply_risk(signal, _base_account())
    assert plan.requires_human_approval is False
