"""Tests for card payload builder."""
from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.account_layer.csv_parser import parse_account_csv
from src.data_layer.mock_provider import MockDataProvider
from src.discovery_layer.candidate_builder import build_candidates
from src.notify_layer.card_builder import build_card_payload
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.risk_layer.risk_engine import apply_risk
from src.schemas import DataMode, DailyRunResult, TickerResearchPacket


def _build_result() -> DailyRunResult:
    account = parse_account_csv("data/sample_account/sample_margin_account.csv")
    provider = MockDataProvider()
    candidates = build_candidates(account, provider)
    analyzed = [c for c in candidates if c.should_analyze]

    position_map = {p.ticker: p for p in account.positions}
    packets, signals, plans = [], [], []
    adapter = MockDebateAdapter()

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
        run_id="test-card-001",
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


def test_card_payload_file_exists():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        assert path.exists()


def test_live_trading_enabled_is_false():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["live_trading_enabled"] is False


def test_confirm_execute_button_disabled():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        payload = json.loads(path.read_text(encoding="utf-8"))
        for card in payload["cards"]:
            confirm_btns = [b for b in card["buttons"] if b["action"] == "CONFIRM_EXECUTE"]
            assert len(confirm_btns) == 1
            assert confirm_btns[0]["enabled"] is False


def test_cards_contain_tickers():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert len(payload["cards"]) >= 1
        for card in payload["cards"]:
            assert "ticker" in card


def test_mode_is_mvp_report_only():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["mode"] == "MVP_REPORT_ONLY"


def test_reject_button_enabled():
    result = _build_result()
    with tempfile.TemporaryDirectory() as tmpdir:
        path = build_card_payload(result, Path(tmpdir))
        payload = json.loads(path.read_text(encoding="utf-8"))
        for card in payload["cards"]:
            reject_btns = [b for b in card["buttons"] if b["action"] == "REJECT"]
            assert len(reject_btns) == 1
            assert reject_btns[0]["enabled"] is True
