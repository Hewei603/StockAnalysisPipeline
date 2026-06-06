"""Tests that default pipeline makes no real network calls."""
from __future__ import annotations

import socket
import pytest
from pathlib import Path
from unittest.mock import patch


def _block_network():
    """Context manager that blocks all network calls."""
    original_connect = socket.socket.connect

    def blocked_connect(self, address):
        raise ConnectionRefusedError(f"Network blocked in test: {address}")

    return patch.object(socket.socket, "connect", blocked_connect)


def test_default_pipeline_no_network(monkeypatch):
    """Default pipeline (mock data) should not make any network calls."""
    import os
    monkeypatch.setenv("FIXED_NOW", "2026-06-05T10:00:00Z")
    monkeypatch.setenv("REAL_DATA_ENABLED", "false")
    monkeypatch.setenv("SEC_PROVIDER_ENABLED", "false")
    monkeypatch.setenv("YFINANCE_PROVIDER_ENABLED", "false")

    csv = str(Path(__file__).parent.parent / "data" / "sample_account" / "sample_margin_account.csv")

    with _block_network():
        from src.main import run_pipeline
        result = run_pipeline(csv)
        assert result is not None
        assert len(result.research_packets) > 0


def test_fake_llm_no_network():
    """FakeLLMClient should not make network calls."""
    from src.reasoning_layer.llm_client import FakeLLMClient
    with _block_network():
        client = FakeLLMClient()
        result = client.complete("Analyze TSLA", "system")
        assert result is not None


def test_mock_debate_adapter_no_network():
    """MockDebateAdapter should not make network calls."""
    from datetime import datetime, timezone
    from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
    from src.schemas import DataMode, MarketSnapshot, TickerResearchPacket
    with _block_network():
        adapter = MockDebateAdapter()
        packet = TickerResearchPacket(
            ticker="TSLA",
            market_snapshot=MarketSnapshot(
                ticker="TSLA", last_price=200.0,
                data_mode=DataMode.MOCK, fetched_at=datetime.now(timezone.utc),
                evidence_ids=["EVD-TSLA-PRICE-abc"],
            ),
            news_events=[],
            social_events=[],
            filing_events=[],
            candidate_reason="test",
            data_quality_score=0.8,
            data_mode=DataMode.MOCK,
            evidence_ids=["EVD-TSLA-PRICE-abc"],
        )
        signal = adapter.analyze(packet)
        assert signal is not None
