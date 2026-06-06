"""Data quality scoring for TickerResearchPacket.

Computes a [0.0, 1.0] quality score based on what data sources are present
and their reliability (data_mode, source_trust, evidence count).

Scoring rules:
  Base score: 1.0
  - Market data MOCK:      -0.35
  - Market data CACHED:    -0.25
  - Market data DEGRADED:  -0.45
  - Filing data DEGRADED:  -0.25
  - No events at all:      -0.20
  - No evidence items:     -0.15
  - Expired cache signal:  -0.10
  - All sources HIGH trust: +0.05 bonus
  Clamped to [0.0, 1.0]
"""
from __future__ import annotations

from src.schemas import DataMode, FilingEvent, MarketSnapshot, NewsEvent, SocialEvent, SourceTrust


def compute_data_quality(
    market: MarketSnapshot,
    news: list[NewsEvent],
    social: list[SocialEvent],
    filings: list[FilingEvent],
    evidence_count: int = 0,
    stale_cache: bool = False,
    source_trust: SourceTrust = SourceTrust.MOCK_ONLY,
) -> float:
    score = 1.0

    if market.data_mode == DataMode.MOCK:
        score -= 0.35
    elif market.data_mode == DataMode.CACHED:
        score -= 0.25
    elif market.data_mode == DataMode.DEGRADED:
        score -= 0.45

    filing_mode = DataMode.MOCK
    if filings:
        filing_mode = filings[0].data_mode
    if filing_mode == DataMode.DEGRADED:
        score -= 0.25

    has_events = bool(news or social or filings)
    if not has_events:
        score -= 0.20

    if evidence_count == 0:
        score -= 0.15

    if stale_cache:
        score -= 0.10

    if source_trust == SourceTrust.HIGH and not stale_cache:
        score += 0.05

    return max(0.0, min(1.0, score))
