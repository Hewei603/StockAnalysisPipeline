"""Tests for report builder."""
from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.account_layer.csv_parser import parse_account_csv
from src.data_layer.mock_provider import MockDataProvider
from src.discovery_layer.candidate_builder import build_candidates
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.report_layer.report_builder import build_report
from src.risk_layer.risk_engine import apply_risk
from src.schemas import DataMode, DailyRunResult


def _build_result() -> DailyRunResult:
    account = parse_account_csv("data/sample_account/sample_margin_account.csv")
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    analyzed = [c for c in candidates if c.should_analyze]

    position_map = {p.ticker: p for p in account.positions}
    packets, signals, plans = [], [], []
    adapter = MockDebateAdapter()

    from src.schemas import TickerResearchPacket
    for c in analyzed[:3]:
        t = c.ticker
        packet = TickerResearchPacket(
            ticker=t,
            account_position=position_map.get(t),
            market_snapshot=provider.get_market_snapshot(t),
            news_events=provider.get_news_events(t),
            social_events=provider.get_social_events(t),
            filing_events=provider.get_filing_events(t),
            candidate_reason=c.reason,
            data_quality_score=0.75,
            data_mode=DataMode.MOCK,
        )
        packets.append(packet)
        signal = adapter.analyze(packet)
        signals.append(signal)
        plans.append(apply_risk(signal, account, position_map.get(t)))

    return DailyRunResult(
        run_id="test-run-001",
        generated_at=datetime.now(timezone.utc),
        account_snapshot=account,
        candidates=candidates,
        research_packets=packets,
        debate_signals=signals,
        risk_plans=plans,
        report_markdown_path="",
        card_payload_path="",
        data_mode=DataMode.MOCK,
    )


def test_report_file_exists():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_report(result, Path(tmpdir))
        assert path.exists()


def test_report_contains_chinese_sections():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_report(result, Path(tmpdir))
        content = path.read_text(encoding="utf-8")
        assert "账户概览" in content
        assert "持仓" in content
        assert "风险声明" in content


def test_report_states_live_trading_disabled():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_report(result, Path(tmpdir))
        content = path.read_text(encoding="utf-8")
        assert "禁用真实交易" in content or "MVP" in content


def test_report_includes_tickers():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_report(result, Path(tmpdir))
        content = path.read_text(encoding="utf-8")
        for ticker in ["TSLA", "NVDA", "AAPL"]:
            # Only check tickers that are in our result
            if any(p.ticker == ticker for p in result.research_packets):
                assert ticker in content


def test_report_contains_disclaimer():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_report(result, Path(tmpdir))
        content = path.read_text(encoding="utf-8")
        assert "不是投资建议" in content
