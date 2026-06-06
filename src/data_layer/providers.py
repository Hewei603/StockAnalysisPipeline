"""Data provider interface."""
from __future__ import annotations

from abc import ABC, abstractmethod

from src.schemas import FilingEvent, MarketSnapshot, NewsEvent, SocialEvent


class DataProvider(ABC):
    """Abstract base for market/news/social/SEC data providers."""

    @abstractmethod
    def get_market_snapshot(self, ticker: str) -> MarketSnapshot:
        ...

    @abstractmethod
    def get_news_events(self, ticker: str) -> list[NewsEvent]:
        ...

    @abstractmethod
    def get_social_events(self, ticker: str) -> list[SocialEvent]:
        ...

    @abstractmethod
    def get_filing_events(self, ticker: str) -> list[FilingEvent]:
        ...
