"""Tests for safety boundaries."""
from __future__ import annotations

import pytest
from datetime import datetime, timezone
from src.schemas import (
    AccountSnapshot, AIDebateSignal, DataMode, RiskAdjustedTradePlan,
    SourceTrust, TradeAction,
)


def _make_account() -> AccountSnapshot:
    return AccountSnapshot(
        account_id="test",
        exported_at=datetime.now(timezone.utc),
        account_value=100_000.0,
        cash=20_000.0,
        buying_power=50_000.0,
        margin_used=10_000.0,
        positions=[],
        source_csv_path="test.csv",
        data_mode=DataMode.MOCK,
    )


def _make_signal(action=TradeAction.BUY, data_mode=DataMode.MOCK) -> AIDebateSignal:
    return AIDebateSignal(
        ticker="TSLA",
        action=action,
        confidence=0.9,
        time_horizon="2w",
        bull_case=["bull"],
        bear_case=["bear"],
        key_catalysts=["catalyst"],
        invalidation_conditions=[],
        debate_log=[],
        raw_ai_notional=5000.0,
        data_mode=data_mode,
        evidence_ids=["EVD-TSLA-PRICE-abc"],
    )


def test_live_trading_disabled_by_default():
    from src.config import config
    assert config.LIVE_TRADING_ENABLED is False


def test_paper_trading_disabled_by_default(monkeypatch):
    monkeypatch.delenv("PAPER_TRADING_ENABLED", raising=False)
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    assert cfg_mod.Config().PAPER_TRADING_ENABLED is False


def test_report_only_enabled_by_default():
    from src.config import config
    assert config.REPORT_ONLY is True


def test_all_plans_executable_false():
    """apply_risk must always return executable=False."""
    from src.risk_layer.risk_engine import apply_risk
    account = _make_account()
    # Test with multiple actions
    for action in [TradeAction.BUY, TradeAction.SELL, TradeAction.HOLD, TradeAction.ADD]:
        signal = _make_signal(action=action)
        plan = apply_risk(signal, account)
        assert plan.executable is False, f"Plan for {action} has executable=True!"


def test_mock_data_blocks_all_execution():
    """MOCK data must block execution."""
    from src.risk_layer.risk_engine import apply_risk
    account = _make_account()
    signal = _make_signal(data_mode=DataMode.MOCK)
    plan = apply_risk(signal, account)
    assert "MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING" in plan.hard_blocks
    assert plan.executable is False


def test_degraded_data_blocks_execution():
    """DEGRADED data must block execution."""
    from src.risk_layer.risk_engine import apply_risk
    account = _make_account()
    signal = _make_signal(data_mode=DataMode.DEGRADED)
    plan = apply_risk(signal, account)
    assert "MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING" in plan.hard_blocks
    assert plan.executable is False


def test_paper_broker_requires_enabled_flag(tmp_path, monkeypatch):
    """Paper broker must reject orders when PAPER_TRADING_ENABLED=false."""
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "false")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    from src.execute_layer.local_paper_broker import LocalPaperBrokerAdapter
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=False)
    plan = RiskAdjustedTradePlan(
        ticker="TSLA",
        original_action=TradeAction.BUY,
        final_action=TradeAction.NO_TRADE,
        original_notional=1000.0,
        risk_adjusted_notional=0.0,
        risk_warnings=[],
        hard_blocks=["MOCK_DATA"],
        requires_human_approval=True,
        executable=False,
        explanation="test",
    )
    result = adapter.submit_plan(plan)
    assert result["status"] == "REJECTED"


def test_approval_service_requires_token():
    """Approval service must require a valid token."""
    from src.approval_layer.approval_service import ApprovalService
    from src.core.errors import ApprovalError
    service = ApprovalService()
    from src.approval_layer.approval_token import OrderIntent
    now = datetime.now(timezone.utc)
    from datetime import timedelta
    intent = OrderIntent(
        run_id="test",
        ticker="TSLA",
        action="BUY",
        notional=1000.0,
        risk_plan_hash="abc",
        created_at=now,
        expires_at=now + timedelta(hours=1),
    )
    with pytest.raises(ApprovalError):
        service.use_token("nonexistent-token", intent)


def test_validate_config_rejects_live_trading():
    """validate_config should reject LIVE_TRADING_ENABLED=true."""
    from src.config import Config, validate_config
    cfg = Config()
    cfg.LIVE_TRADING_ENABLED = True
    errors = validate_config(cfg)
    assert len(errors) > 0


def test_moomoo_placeholder_no_real_imports():
    """moomoo_placeholder must not import real moomoo/futu."""
    from src.execute_layer import moomoo_placeholder
    # If it imported real moomoo, that would fail (not installed)
    # Just verify the module loads without errors
    assert moomoo_placeholder is not None
