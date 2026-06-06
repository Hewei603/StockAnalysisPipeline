"""Tests for data quality scoring."""
from __future__ import annotations

from datetime import datetime, timezone

from src.data_layer.data_quality import compute_data_quality
from src.schemas import DataMode, FilingEvent, MarketSnapshot, NewsEvent, SocialEvent

_NOW = datetime(2026, 6, 4, 20, 0, 0, tzinfo=timezone.utc)


def _market(mode: DataMode) -> MarketSnapshot:
    return MarketSnapshot(
        ticker="TEST",
        last_price=100.0,
        data_mode=mode,
        fetched_at=_NOW,
    )


def _news(mode: DataMode = DataMode.MOCK) -> NewsEvent:
    return NewsEvent(
        ticker="TEST",
        headline="h",
        summary="s",
        source="mock",
        published_at=_NOW,
        importance_score=0.5,
        sentiment_score=0.1,
        data_mode=mode,
    )


def _filing(mode: DataMode = DataMode.MOCK) -> FilingEvent:
    return FilingEvent(
        ticker="TEST",
        form_type="10-K",
        filed_at=_NOW,
        summary="Annual report",
        risk_flags=[],
        data_mode=mode,
    )


def test_live_market_with_events_is_high():
    score = compute_data_quality(_market(DataMode.LIVE), [_news()], [], [_filing()])
    assert score >= 0.75


def test_mock_market_reduces_score():
    score_live = compute_data_quality(_market(DataMode.LIVE), [_news()], [], [_filing()])
    score_mock = compute_data_quality(_market(DataMode.MOCK), [_news()], [], [_filing()])
    assert score_mock < score_live


def test_degraded_market_reduces_most():
    score_mock = compute_data_quality(_market(DataMode.MOCK), [_news()], [], [_filing()])
    score_deg = compute_data_quality(_market(DataMode.DEGRADED), [_news()], [], [_filing()])
    assert score_deg < score_mock


def test_no_events_reduces_score():
    score_with = compute_data_quality(_market(DataMode.LIVE), [_news()], [], [])
    score_without = compute_data_quality(_market(DataMode.LIVE), [], [], [])
    assert score_without < score_with


def test_score_clamped_to_zero():
    # Worst case: degraded market + degraded filings + no events
    score = compute_data_quality(
        _market(DataMode.DEGRADED), [], [],
        [FilingEvent(
            ticker="TEST", form_type="8-K", filed_at=_NOW,
            summary="s", risk_flags=[], data_mode=DataMode.DEGRADED,
        )]
    )
    assert score >= 0.0


def test_score_never_exceeds_one():
    score = compute_data_quality(
        _market(DataMode.LIVE), [_news()] * 5, [], [_filing()] * 3
    )
    assert score <= 1.0


def test_cached_market_penalty_less_than_degraded():
    score_cached = compute_data_quality(_market(DataMode.CACHED), [], [], [])
    score_degraded = compute_data_quality(_market(DataMode.DEGRADED), [], [], [])
    assert score_cached > score_degraded


def test_mock_market_base_around_expected():
    # 1.0 - 0.35 (mock) - 0.20 (no events) - 0.15 (no evidence) = 0.30
    score = compute_data_quality(_market(DataMode.MOCK), [], [], [])
    assert abs(score - 0.30) < 0.001
