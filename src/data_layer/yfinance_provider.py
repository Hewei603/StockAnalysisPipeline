"""yfinance research price provider.

Fetches price snapshots via yfinance for research purposes ONLY.
yfinance is a LAZY import — if not installed, this provider degrades gracefully.

Safety:
- data_mode is always LIVE or CACHED, never changes risk_engine behavior directly
- source_trust = RESEARCH_ONLY → risk engine must NOT promote to executable trade
- Requires YFINANCE_PROVIDER_ENABLED=true AND REAL_DATA_ENABLED=true to activate
- File-based TTL cache under DATA_CACHE_DIR/yfinance/
- On any import/network error, returns DEGRADED MarketSnapshot

Never import this file at module level in src/main.py or any always-loaded module.
The provider_registry imports it lazily only when YFINANCE_PROVIDER_ENABLED=true.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Optional

from src.config import config
from src.data_layer.cache import FileCache
from src.data_layer.providers import DataProvider
from src.schemas import (
    DataMode,
    FilingEvent,
    MarketSnapshot,
    NewsEvent,
    ProviderHealthReport,
    ProviderType,
    RawSourceRecord,
    SocialEvent,
    SourceTrust,
    SourceType,
)


def _yfinance_available() -> bool:
    try:
        import importlib
        importlib.import_module("yfinance")
        return True
    except ImportError:
        return False


class YFinancePriceProvider(DataProvider):
    """Research-only price snapshots via yfinance.

    This provider is RESEARCH_ONLY — its data must never drive executable trades.
    The risk engine enforces this via source_trust checks, and the pipeline
    ensures YFINANCE_PRICE_MODE=RESEARCH_ONLY is respected.
    """

    def __init__(self) -> None:
        cache_dir = f"{config.DATA_CACHE_DIR}/yfinance"
        self._cache = FileCache(
            cache_dir, ttl_seconds=config.YFINANCE_CACHE_TTL_SECONDS
        )
        self._available = _yfinance_available()
        self.tickers_served: list[str] = []
        self.error_message: Optional[str] = None
        self._status = "ok" if self._available else "degraded"
        if not self._available:
            self.error_message = (
                "yfinance not installed. Run: pip install -r requirements-realdata.txt"
            )

    def _degraded_snapshot(self, ticker: str, reason: str) -> MarketSnapshot:
        return MarketSnapshot(
            ticker=ticker,
            last_price=0.01,  # non-zero to pass validator
            data_mode=DataMode.DEGRADED,
            fetched_at=datetime.now(timezone.utc),
        )

    def get_market_snapshot(self, ticker: str) -> MarketSnapshot:
        if not self._available:
            return self._degraded_snapshot(ticker, "yfinance not installed")

        cache_key = f"yfinance:snapshot:{ticker}"
        cached_str = self._cache.get(cache_key, ttl_seconds=config.YFINANCE_CACHE_TTL_SECONDS)

        if cached_str is not None:
            try:
                d = json.loads(cached_str)
                self.tickers_served.append(ticker)
                return MarketSnapshot(
                    ticker=ticker,
                    last_price=float(d["last_price"]),
                    prev_close=d.get("prev_close"),
                    change_pct=d.get("change_pct"),
                    volume=d.get("volume"),
                    avg_volume_20d=d.get("avg_volume_20d"),
                    ma50=d.get("ma50"),
                    atr_14=d.get("atr_14"),
                    data_mode=DataMode.CACHED,
                    fetched_at=datetime.fromisoformat(d["fetched_at"]),
                )
            except (json.JSONDecodeError, KeyError, ValueError):
                pass  # fall through to live fetch

        try:
            import yfinance as yf  # lazy import
            tk = yf.Ticker(ticker)
            info = tk.fast_info
            hist = tk.history(period="60d", auto_adjust=True)

            last_price = float(getattr(info, "last_price", 0) or 0)
            prev_close = float(getattr(info, "previous_close", 0) or 0) or None
            volume = int(getattr(info, "last_volume", 0) or 0) or None
            three_month_avg_vol = int(getattr(info, "three_month_average_volume", 0) or 0) or None

            change_pct = None
            if last_price and prev_close:
                change_pct = (last_price - prev_close) / prev_close * 100

            ma50 = None
            atr_14 = None
            if len(hist) >= 50:
                ma50 = float(hist["Close"].tail(50).mean())
            if len(hist) >= 15:
                high_low = hist["High"] - hist["Low"]
                atr_14 = float(high_low.tail(14).mean())

            if last_price <= 0:
                return self._degraded_snapshot(ticker, "yfinance returned zero price")

            fetched_at = datetime.now(timezone.utc)
            payload = {
                "last_price": last_price,
                "prev_close": prev_close,
                "change_pct": change_pct,
                "volume": volume,
                "avg_volume_20d": three_month_avg_vol,
                "ma50": ma50,
                "atr_14": atr_14,
                "fetched_at": fetched_at.isoformat(),
            }
            self._cache.set(cache_key, json.dumps(payload), source_name="yfinance")
            self.tickers_served.append(ticker)
            return MarketSnapshot(
                ticker=ticker,
                last_price=last_price,
                prev_close=prev_close,
                change_pct=change_pct,
                volume=volume,
                avg_volume_20d=three_month_avg_vol,
                ma50=ma50,
                atr_14=atr_14,
                data_mode=DataMode.LIVE,
                fetched_at=fetched_at,
            )

        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
            self._status = "degraded"
            return self._degraded_snapshot(ticker, str(exc))

    def get_news_events(self, ticker: str) -> list[NewsEvent]:
        return []  # yfinance news is unreliable; use a dedicated news provider

    def get_social_events(self, ticker: str) -> list[SocialEvent]:
        return []

    def get_filing_events(self, ticker: str) -> list[FilingEvent]:
        return []  # use SecEdgarProvider for filings

    def get_source_record(self, ticker: str) -> RawSourceRecord:
        return RawSourceRecord(
            source_type=SourceType.PRICE,
            source_name="yfinance",
            source_trust=SourceTrust.RESEARCH_ONLY,
            url=f"https://finance.yahoo.com/quote/{ticker}",
            fetched_at=datetime.now(timezone.utc),
            data_mode=DataMode.LIVE if self._available else DataMode.DEGRADED,
        )

    def health_report(self, tickers: list[str]) -> ProviderHealthReport:
        return ProviderHealthReport(
            provider_name="YFinancePriceProvider",
            provider_type=ProviderType.PRICE.value,
            data_mode=DataMode.LIVE if self._status == "ok" else DataMode.DEGRADED,
            status=self._status,
            tickers_served=list(set(self.tickers_served)),
            error_message=self.error_message,
            source_trust=SourceTrust.RESEARCH_ONLY,
            fetched_at=datetime.now(timezone.utc),
        )
