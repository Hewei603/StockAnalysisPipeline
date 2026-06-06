"""Candidate ticker universe builder.

Combines current holdings + watchlist + high-importance mock events,
deduplicates, and limits to MAX_CANDIDATES.
"""
from __future__ import annotations

from src.config import config
from src.data_layer.providers import DataProvider
from src.schemas import AccountSnapshot, CandidateTicker


def build_candidates(
    account: AccountSnapshot,
    provider: DataProvider,
) -> list[CandidateTicker]:
    """Return a deduplicated, scored list of candidate tickers to analyze."""

    held_tickers: set[str] = {p.ticker for p in account.positions}

    # Seed with watchlist and holdings
    universe: dict[str, dict] = {}

    for ticker in held_tickers:
        universe[ticker] = {"reason": "current_holding", "already_held": True}

    for ticker in config.WATCHLIST:
        if ticker not in universe:
            universe[ticker] = {"reason": "watchlist", "already_held": False}

    # Score each candidate using mock event importance
    candidates: list[CandidateTicker] = []
    for ticker, meta in universe.items():
        news = provider.get_news_events(ticker)
        filings = provider.get_filing_events(ticker)
        social = provider.get_social_events(ticker)

        event_score = 0.0
        if news:
            event_score = max(event_score, max(n.importance_score for n in news))
        if filings:
            event_score = max(event_score, 0.50)  # any filing adds weight
        if social:
            event_score = max(event_score, max(s.importance_score for s in social) * 0.8)

        # Liquidity proxy: presence in known watchlist = higher score
        liquidity_score = 0.90 if ticker in config.WATCHLIST else 0.60

        candidates.append(
            CandidateTicker(
                ticker=ticker,
                reason=meta["reason"],
                event_score=round(event_score, 4),
                liquidity_score=liquidity_score,
                already_held=meta["already_held"],
                should_analyze=True,
            )
        )

    # Sort: holdings first, then by event_score desc
    candidates.sort(key=lambda c: (not c.already_held, -c.event_score))

    # Apply MAX_CANDIDATES limit, but always include held tickers
    held_candidates = [c for c in candidates if c.already_held]
    other_candidates = [c for c in candidates if not c.already_held]

    max_others = max(0, config.MAX_CANDIDATES - len(held_candidates))
    selected = held_candidates + other_candidates[:max_others]

    # Mark non-selected as should_analyze=False
    selected_tickers = {c.ticker for c in selected}
    for c in candidates:
        if c.ticker not in selected_tickers:
            c.should_analyze = False

    return candidates  # return full list; only selected have should_analyze=True
