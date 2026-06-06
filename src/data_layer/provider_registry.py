"""Provider registry — selects active data providers based on config.

Default behavior (all flags false):
  - MockDataProvider only, all data_mode=MOCK

When REAL_DATA_ENABLED=true:
  - SEC_PROVIDER_ENABLED=true  → add SecEdgarProvider for filings
  - YFINANCE_PROVIDER_ENABLED=true → add YFinancePriceProvider for prices

The registry never imports yfinance or other heavy deps at module level;
those imports are deferred inside the provider classes.

Returns a ProviderBundle with clear separation of responsibilities:
  - price_provider: provides MarketSnapshot
  - filing_provider: provides FilingEvent list
  - news_social_provider: provides NewsEvent + SocialEvent lists
  - health: list of ProviderHealthReport for all active providers
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from src.config import config
from src.data_layer.mock_provider import MockDataProvider
from src.data_layer.providers import DataProvider
from src.schemas import DataMode, ProviderHealthReport, ProviderType, SourceTrust


@dataclass
class ProviderBundle:
    """Active providers for a single pipeline run."""
    price_provider: DataProvider
    filing_provider: DataProvider
    news_social_provider: DataProvider
    health: list[ProviderHealthReport] = field(default_factory=list)

    @property
    def provider_names(self) -> list[str]:
        seen: set[int] = set()
        names: list[str] = []
        for p in (self.price_provider, self.filing_provider, self.news_social_provider):
            if id(p) not in seen:
                seen.add(id(p))
                names.append(type(p).__name__)
        return names


def _mock_health(mock: MockDataProvider, tickers: list[str]) -> ProviderHealthReport:
    return ProviderHealthReport(
        provider_name="MockDataProvider",
        provider_type=ProviderType.MOCK.value,
        data_mode=DataMode.MOCK,
        status="ok",
        tickers_served=tickers,
        source_trust=SourceTrust.MOCK_ONLY,
        fetched_at=datetime.now(timezone.utc),
        records_returned=len(tickers),
    )


def build_provider_bundle(tickers: list[str]) -> ProviderBundle:
    """Construct the active provider set for the given ticker list.

    Safe by default: returns mock-only unless REAL_DATA_ENABLED=true.
    """
    mock = MockDataProvider()

    if not config.REAL_DATA_ENABLED:
        return ProviderBundle(
            price_provider=mock,
            filing_provider=mock,
            news_social_provider=mock,
            health=[_mock_health(mock, tickers)],
        )

    # Real-data mode: compose providers
    price_provider: DataProvider = mock
    filing_provider: DataProvider = mock
    health: list[ProviderHealthReport] = []

    if config.YFINANCE_PROVIDER_ENABLED:
        # Lazy import — only when enabled, avoids heavy dep at module level
        from src.data_layer.yfinance_provider import YFinancePriceProvider
        yf_provider = YFinancePriceProvider()
        price_provider = yf_provider
        health.append(yf_provider.health_report(tickers))

    if config.SEC_PROVIDER_ENABLED:
        from src.data_layer.sec_provider import SecEdgarProvider
        sec_provider = SecEdgarProvider()
        filing_provider = sec_provider
        health.append(sec_provider.health_report(tickers))

    # Mock always covers news/social (no real provider for those in MVP-1A)
    health.append(_mock_health(mock, tickers))

    return ProviderBundle(
        price_provider=price_provider,
        filing_provider=filing_provider,
        news_social_provider=mock,
        health=health,
    )
