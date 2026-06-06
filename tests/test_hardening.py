"""MVP-0.1 acceptance hardening tests.

Covers all strengthened requirements from the MVP-0.1 spec:
- safe defaults (report_only, live_trading_enabled, paper_trading_enabled)
- MOCK/DEGRADED forces NO_TRADE or WATCH
- all plans executable=false
- CONFIRM_EXECUTE always disabled
- schema_version present
- run_metadata fields correct
- provider health present
- UTF-8 JSON output (Chinese text not corrupted)
- FIXED_NOW / RUN_DATE deterministic mode
- external/ not imported in a way that fails
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.schemas import (
    DataMode,
    DailyRunResult,
    ProviderHealthReport,
    RunMetadata,
    SCHEMA_VERSION,
    TradeAction,
)


# ── Helper: build a full pipeline result ─────────────────────────────────────

def _run_pipeline() -> DailyRunResult:
    from src.main import run_pipeline
    return run_pipeline("data/sample_account/sample_margin_account.csv")


# ── Config defaults ───────────────────────────────────────────────────────────

def test_report_only_defaults_true():
    from src.config import Config
    c = Config()
    assert c.REPORT_ONLY is True


def test_live_trading_enabled_defaults_false():
    from src.config import Config
    c = Config()
    assert c.LIVE_TRADING_ENABLED is False


def test_paper_trading_enabled_defaults_false():
    from src.config import Config
    c = Config()
    assert c.PAPER_TRADING_ENABLED is False


# ── Schema version ────────────────────────────────────────────────────────────

def test_schema_version_constant_set():
    assert SCHEMA_VERSION and isinstance(SCHEMA_VERSION, str)
    parts = SCHEMA_VERSION.split(".")
    assert len(parts) == 3, "schema_version must be semver X.Y.Z"


def test_daily_run_result_carries_schema_version():
    result = _run_pipeline()
    assert result.schema_version == SCHEMA_VERSION


def test_card_payload_has_schema_version():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    assert payload["schema_version"] == SCHEMA_VERSION


def test_report_contains_schema_version():
    result = _run_pipeline()
    content = Path(result.report_markdown_path).read_text(encoding="utf-8")
    assert SCHEMA_VERSION in content


# ── Run metadata ──────────────────────────────────────────────────────────────

def test_run_metadata_present():
    result = _run_pipeline()
    assert result.run_metadata is not None


def test_run_metadata_live_trading_false():
    result = _run_pipeline()
    assert result.run_metadata.live_trading_enabled is False


def test_run_metadata_paper_trading_false():
    result = _run_pipeline()
    assert result.run_metadata.paper_trading_enabled is False


def test_run_metadata_report_only_true():
    result = _run_pipeline()
    assert result.run_metadata.report_only is True


def test_run_metadata_data_mode_mock():
    result = _run_pipeline()
    assert result.run_metadata.data_mode == DataMode.MOCK


def test_run_metadata_provider_names_nonempty():
    result = _run_pipeline()
    assert len(result.run_metadata.provider_names) > 0


def test_card_run_metadata_live_trading_false():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    assert payload["live_trading_enabled"] is False
    assert payload["paper_trading_enabled"] is False
    assert payload["report_only"] is True
    rm = payload.get("run_metadata")
    assert rm is not None
    assert rm["live_trading_enabled"] is False


# ── Provider health ───────────────────────────────────────────────────────────

def test_provider_health_present():
    result = _run_pipeline()
    assert len(result.provider_health) >= 1


def test_provider_health_data_mode_mock():
    result = _run_pipeline()
    for ph in result.provider_health:
        assert ph.data_mode == DataMode.MOCK


def test_provider_health_in_card_payload():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    assert "provider_health" in payload
    assert len(payload["provider_health"]) >= 1


def test_provider_health_in_report():
    result = _run_pipeline()
    content = Path(result.report_markdown_path).read_text(encoding="utf-8")
    assert "数据提供商" in content


# ── Safety invariants ─────────────────────────────────────────────────────────

def test_all_plans_executable_false():
    result = _run_pipeline()
    assert len(result.risk_plans) > 0
    for plan in result.risk_plans:
        assert plan.executable is False, f"{plan.ticker}.executable should be False"


def test_mock_data_forces_no_trade_or_watch():
    """Every plan from MOCK data must have final_action in NO_TRADE or WATCH."""
    from src.data_layer.mock_provider import MockDataProvider
    from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
    from src.risk_layer.risk_engine import apply_risk
    from src.schemas import TickerResearchPacket, AccountSnapshot, Position
    from src.config import config

    now = datetime.now(timezone.utc)
    account = AccountSnapshot(
        account_id="T", exported_at=now, account_value=100_000,
        cash=20_000, buying_power=50_000, margin_used=10_000,
        positions=[], source_csv_path="t.csv", data_mode=DataMode.MOCK,
    )
    provider = MockDataProvider()
    adapter = MockDebateAdapter()

    for ticker in ["TSLA", "NVDA", "AAPL", "MSFT", "SPY", "QQQ"]:
        packet = TickerResearchPacket(
            ticker=ticker,
            market_snapshot=provider.get_market_snapshot(ticker),
            news_events=provider.get_news_events(ticker),
            social_events=provider.get_social_events(ticker),
            filing_events=provider.get_filing_events(ticker),
            candidate_reason="test",
            data_quality_score=0.75,
            data_mode=DataMode.MOCK,
        )
        signal = adapter.analyze(packet)
        assert signal.data_mode == DataMode.MOCK

        plan = apply_risk(signal, account)
        assert plan.final_action in (TradeAction.NO_TRADE, TradeAction.WATCH), (
            f"{ticker}: MOCK data produced final_action={plan.final_action.value}"
        )
        assert plan.executable is False
        assert plan.risk_adjusted_notional == 0.0


def test_degraded_data_forces_no_trade_or_watch():
    from src.risk_layer.risk_engine import apply_risk
    from src.schemas import AIDebateSignal, DebateRound, AccountSnapshot
    now = datetime.now(timezone.utc)
    account = AccountSnapshot(
        account_id="T", exported_at=now, account_value=100_000,
        cash=20_000, buying_power=50_000, margin_used=10_000,
        positions=[], source_csv_path="t.csv", data_mode=DataMode.DEGRADED,
    )
    for action in [TradeAction.BUY, TradeAction.ADD, TradeAction.SELL]:
        signal = AIDebateSignal(
            ticker="TSLA", action=action, confidence=0.9,
            time_horizon="1w", bull_case=["b"], bear_case=["be"],
            key_catalysts=["c"], invalidation_conditions=["i"],
            debate_log=[
                DebateRound(round_index=1, bull_argument="b1", bear_argument="be1", judge_comment="j1"),
                DebateRound(round_index=2, bull_argument="b2", bear_argument="be2", judge_comment="j2"),
            ],
            raw_ai_notional=5000.0,
            data_mode=DataMode.DEGRADED,
        )
        plan = apply_risk(signal, account)
        assert plan.final_action in (TradeAction.NO_TRADE, TradeAction.WATCH)
        assert plan.executable is False
        assert plan.risk_adjusted_notional == 0.0


def test_confirm_execute_always_disabled():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    for card in payload["cards"]:
        for btn in card["buttons"]:
            if btn["action"] == "CONFIRM_EXECUTE":
                assert btn["enabled"] is False, (
                    f"CONFIRM_EXECUTE button is enabled for {card['ticker']}"
                )


# ── UTF-8 / Chinese text integrity ───────────────────────────────────────────

def test_card_payload_is_valid_utf8():
    result = _run_pipeline()
    raw = Path(result.card_payload_path).read_bytes()
    text = raw.decode("utf-8")  # would raise if not valid UTF-8
    assert "禁用真实交易" in text or "MVP" in text


def test_report_is_valid_utf8_with_chinese():
    result = _run_pipeline()
    raw = Path(result.report_markdown_path).read_bytes()
    text = raw.decode("utf-8")
    assert "账户概览" in text
    assert "风险声明" in text


def test_run_result_json_is_valid_utf8():
    result = _run_pipeline()
    result_json = Path(result.report_markdown_path).parent / "daily_run_result.json"
    raw = result_json.read_bytes()
    parsed = json.loads(raw.decode("utf-8"))
    assert parsed["run_id"] == result.run_id


def test_card_payload_chinese_disclaimer_not_garbled():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    disclaimer = payload.get("disclaimer", "")
    # Should contain recognizable Chinese characters
    assert "不是投资建议" in disclaimer


# ── FIXED_NOW deterministic mode ─────────────────────────────────────────────

def test_get_now_returns_datetime():
    from src.config import get_now
    dt = get_now()
    assert isinstance(dt, datetime)
    assert dt.tzinfo is not None


def test_fixed_now_env_var(monkeypatch):
    monkeypatch.setenv("FIXED_NOW", "2026-01-15T20:00:00Z")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    dt = cfg_mod.get_now()
    assert dt.year == 2026
    assert dt.month == 1
    assert dt.day == 15
    assert dt.hour == 20
    reload(cfg_mod)  # restore


def test_run_date_env_var(monkeypatch):
    monkeypatch.setenv("RUN_DATE", "2026-03-01")
    monkeypatch.delenv("FIXED_NOW", raising=False)
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    dt = cfg_mod.get_now()
    assert dt.year == 2026
    assert dt.month == 3
    assert dt.day == 1
    reload(cfg_mod)  # restore


def test_fixed_now_invalid_falls_back_to_real_clock(monkeypatch):
    monkeypatch.setenv("FIXED_NOW", "not-a-date")
    monkeypatch.delenv("RUN_DATE", raising=False)
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    dt = cfg_mod.get_now()
    # Should return a real datetime (year >= 2026)
    assert dt.year >= 2026
    reload(cfg_mod)


# ── External repo import safety ───────────────────────────────────────────────

def test_importing_src_does_not_import_tradingagents():
    """Importing src packages must not transitively import TradingAgents deps."""
    import sys
    # These heavy deps must NOT be loaded as a side-effect of our imports
    heavy_deps = ["yfinance", "langgraph", "langchain", "questionary"]
    for dep in heavy_deps:
        assert dep not in sys.modules, (
            f"'{dep}' was imported as a side-effect of src/ imports. "
            "This violates the no-heavy-dependency rule."
        )


def test_mock_provider_has_no_network_imports():
    """MockDataProvider must not import any network library."""
    import sys
    import src.data_layer.mock_provider  # noqa: F401
    network_libs = ["requests", "httpx", "aiohttp", "urllib3"]
    for lib in network_libs:
        # Only fail if the lib was just introduced by our import
        # (it may already be present from other test infra — check the module itself)
        mock_src = Path(__file__).parent.parent / "src" / "data_layer" / "mock_provider.py"
        content = mock_src.read_text(encoding="utf-8")
        assert f"import {lib}" not in content, (
            f"mock_provider.py imports '{lib}' — no network libs allowed"
        )
