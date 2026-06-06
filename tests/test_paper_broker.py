"""Tests for LocalPaperBrokerAdapter."""
from __future__ import annotations

import json
import pytest
from pathlib import Path
from datetime import datetime, timezone
from src.schemas import RiskAdjustedTradePlan, TradeAction
from src.execute_layer.local_paper_broker import LocalPaperBrokerAdapter


def _make_plan(ticker="TSLA", final_action=TradeAction.NO_TRADE, executable=False) -> RiskAdjustedTradePlan:
    return RiskAdjustedTradePlan(
        ticker=ticker,
        original_action=TradeAction.BUY,
        final_action=final_action,
        original_notional=1000.0,
        risk_adjusted_notional=0.0,
        risk_warnings=["MVP_REPORT_ONLY"],
        hard_blocks=["MOCK_DATA"],
        requires_human_approval=True,
        executable=executable,
        explanation="Test plan",
    )


def test_paper_broker_disabled_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "false")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=False)
    plan = _make_plan()
    result = adapter.submit_plan(plan)
    assert result["status"] == "REJECTED"
    assert "PAPER_TRADING_ENABLED" in result["reason"]
    # No ledger entry
    ledger = tmp_path / "ledger.jsonl"
    assert not ledger.exists()


def test_paper_broker_writes_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "true")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=False)
    plan = _make_plan()
    result = adapter.submit_plan(plan)
    assert result["simulated"] is True
    ledger = tmp_path / "ledger.jsonl"
    assert ledger.exists()
    entries = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
    assert len(entries) == 1
    assert entries[0]["ticker"] == "TSLA"


def test_paper_broker_marks_simulated(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "true")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=False)
    plan = _make_plan()
    result = adapter.submit_plan(plan)
    assert result["simulated"] is True
    assert "SIMULATED" in result["status"]


def test_paper_broker_requires_approval_token(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "true")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=True)
    plan = _make_plan()
    result = adapter.submit_plan(plan, approval_token_id=None)
    assert result["status"] == "REJECTED"
    assert "APPROVAL_REQUIRED" in result["reason"]


def test_paper_broker_accepts_approval_token(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER_TRADING_ENABLED", "true")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    adapter = LocalPaperBrokerAdapter(ledger_dir=tmp_path, require_approval=True)
    plan = _make_plan()
    result = adapter.submit_plan(plan, approval_token_id="fake-token-id")
    assert result["simulated"] is True
    assert result["status"] != "REJECTED"


def test_paper_broker_health_check():
    adapter = LocalPaperBrokerAdapter()
    health = adapter.health_check()
    assert health["status"] == "ok"
    assert health["supports_live_trading"] is False
