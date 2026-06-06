"""SEC EDGAR data provider.

Fetches filing events from the SEC EDGAR public API.
Uses only stdlib (urllib.request) — no extra packages required.

Features:
- CIK lookup via company_tickers.json (cached)
- Recent filings via submissions endpoint
- File-based TTL cache under DATA_CACHE_DIR/sec/
- Rate limiting (max SEC_RATE_LIMIT_PER_SECOND requests/sec)
- Graceful degradation: returns DEGRADED data on any network/parse error
- data_mode=LIVE for fresh fetches, CACHED for cache hits, DEGRADED on error

Safe defaults:
- If SEC_PROVIDER_ENABLED=false, this module is never instantiated
- No credentials required (SEC EDGAR is public)
- SEC fair access: User-Agent header required per SEC policy
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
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

_SEC_BASE = "https://data.sec.gov"
_TICKERS_URL = f"{_SEC_BASE}/submissions/CIK{{cik:010d}}.json"
_COMPANY_TICKERS_URL = f"{_SEC_BASE}/files/company_tickers.json"

_SUPPORTED_FORMS = {"10-K", "10-Q", "8-K", "S-1", "6-K", "13F-HR", "4"}

_MIN_INTERVAL = 1.0 / max(config.SEC_RATE_LIMIT_PER_SECOND, 1)


class SecEdgarProvider(DataProvider):
    """Fetches SEC EDGAR filing events for a given ticker.

    Market/news/social data are NOT provided by this class — callers should
    compose with MockDataProvider or another price provider.
    """

    def __init__(self) -> None:
        cache_dir = f"{config.DATA_CACHE_DIR}/sec"
        self._cache = FileCache(cache_dir, ttl_seconds=config.SEC_CACHE_TTL_SECONDS)
        self._cik_map: Optional[dict[str, int]] = None  # ticker -> CIK int
        self._last_request_time: float = 0.0
        self._user_agent = config.SEC_USER_AGENT
        self.tickers_served: list[str] = []
        self.error_message: Optional[str] = None
        self._status = "ok"

    # ── Rate limiting ─────────────────────────────────────────────────────────

    def _rate_limit(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < _MIN_INTERVAL:
            time.sleep(_MIN_INTERVAL - elapsed)
        self._last_request_time = time.monotonic()

    # ── HTTP fetch with cache ─────────────────────────────────────────────────

    def _fetch(self, url: str, cache_key: str) -> tuple[Optional[str], bool]:
        """Return (payload_str, cache_hit). None payload means network error."""
        cached = self._cache.get(cache_key, ttl_seconds=config.SEC_CACHE_TTL_SECONDS)
        if cached is not None:
            return cached, True

        self._rate_limit()
        req = urllib.request.Request(url, headers={"User-Agent": self._user_agent})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = resp.read().decode("utf-8")
            self._cache.set(cache_key, payload, source_name="SEC EDGAR")
            return payload, False
        except (urllib.error.URLError, OSError, UnicodeDecodeError) as exc:
            self.error_message = str(exc)
            self._status = "degraded"
            return None, False

    # ── CIK lookup ────────────────────────────────────────────────────────────

    def _load_cik_map(self) -> dict[str, int]:
        if self._cik_map is not None:
            return self._cik_map

        payload, _ = self._fetch(_COMPANY_TICKERS_URL, "sec:company_tickers")
        if payload is None:
            self._cik_map = {}
            return {}

        try:
            raw = json.loads(payload)
            # Shape: {"0": {"cik_str": ..., "ticker": ..., "title": ...}, ...}
            result: dict[str, int] = {}
            for entry in raw.values():
                t = str(entry.get("ticker", "")).upper()
                cik = int(entry.get("cik_str", 0))
                if t and cik:
                    result[t] = cik
            self._cik_map = result
            return result
        except (json.JSONDecodeError, KeyError, ValueError):
            self._cik_map = {}
            return {}

    def _get_cik(self, ticker: str) -> Optional[int]:
        return self._load_cik_map().get(ticker.upper())

    # ── Filing fetch ──────────────────────────────────────────────────────────

    def _fetch_filings(self, ticker: str) -> tuple[list[dict], DataMode, bool]:
        """Return (filing_dicts, data_mode, cache_hit)."""
        cik = self._get_cik(ticker)
        if cik is None:
            return [], DataMode.DEGRADED, False

        url = _TICKERS_URL.format(cik=cik)
        cache_key = f"sec:submissions:{cik}"
        payload, cache_hit = self._fetch(url, cache_key)
        if payload is None:
            return [], DataMode.DEGRADED, False

        try:
            data = json.loads(payload)
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            dates = recent.get("filingDate", [])
            accessions = recent.get("accessionNumber", [])
            primary_docs = recent.get("primaryDocument", [])

            results = []
            for form, date_str, acc, doc in zip(forms, dates, accessions, primary_docs):
                if form not in _SUPPORTED_FORMS:
                    continue
                results.append({
                    "form_type": form,
                    "filing_date": date_str,
                    "accession_number": acc,
                    "primary_document": doc,
                    "cik": cik,
                })
            mode = DataMode.CACHED if cache_hit else DataMode.LIVE
            return results, mode, cache_hit
        except (json.JSONDecodeError, KeyError, TypeError):
            return [], DataMode.DEGRADED, False

    # ── DataProvider interface ────────────────────────────────────────────────

    def get_market_snapshot(self, ticker: str) -> MarketSnapshot:
        raise NotImplementedError(
            "SecEdgarProvider does not provide price data. "
            "Compose with a price provider."
        )

    def get_news_events(self, ticker: str) -> list[NewsEvent]:
        return []  # SEC EDGAR does not produce news events

    def get_social_events(self, ticker: str) -> list[SocialEvent]:
        return []  # SEC EDGAR does not produce social events

    def get_filing_events(self, ticker: str) -> list[FilingEvent]:
        filing_dicts, mode, _ = self._fetch_filings(ticker)

        if mode == DataMode.DEGRADED:
            return [
                FilingEvent(
                    ticker=ticker,
                    form_type="UNKNOWN",
                    filed_at=datetime.now(timezone.utc),
                    summary="SEC data unavailable (network error or unknown ticker)",
                    risk_flags=["sec_data_unavailable"],
                    data_mode=DataMode.DEGRADED,
                )
            ]

        if not filing_dicts:
            return []

        self.tickers_served.append(ticker)
        events: list[FilingEvent] = []
        for fd in filing_dicts[:10]:  # limit to 10 most recent
            try:
                filed_at = datetime.strptime(fd["filing_date"], "%Y-%m-%d").replace(
                    tzinfo=timezone.utc
                )
            except (ValueError, KeyError):
                filed_at = datetime.now(timezone.utc)

            acc = fd.get("accession_number", "")
            cik = fd.get("cik", "")
            doc = fd.get("primary_document", "")
            ev_url = (
                f"https://www.sec.gov/Archives/edgar/data/{cik}/"
                f"{acc.replace('-', '')}/{doc}"
                if acc and cik
                else None
            )
            events.append(
                FilingEvent(
                    ticker=ticker,
                    form_type=fd["form_type"],
                    filed_at=filed_at,
                    summary=(
                        f"SEC filing {fd['form_type']} accepted at "
                        f"{fd['filing_date']}; accession {acc}"
                    ),
                    risk_flags=[],
                    evidence_url=ev_url,
                    data_mode=mode,
                )
            )
        return events

    def get_source_record(self, ticker: str) -> RawSourceRecord:
        """Return a RawSourceRecord for audit trail."""
        return RawSourceRecord(
            source_type=SourceType.SEC,
            source_name="SEC EDGAR",
            source_trust=SourceTrust.HIGH,
            url=_COMPANY_TICKERS_URL,
            fetched_at=datetime.now(timezone.utc),
            data_mode=DataMode.LIVE,
        )

    def health_report(self, tickers: list[str]) -> ProviderHealthReport:
        return ProviderHealthReport(
            provider_name="SecEdgarProvider",
            provider_type=ProviderType.SEC.value,
            data_mode=DataMode.LIVE if self._status == "ok" else DataMode.DEGRADED,
            status=self._status,
            tickers_served=list(set(self.tickers_served)),
            error_message=self.error_message,
            source_trust=SourceTrust.HIGH,
            fetched_at=datetime.now(timezone.utc),
        )
