"""EvidenceStore — collects EvidenceItems for a run and writes evidence_manifest.json.

Usage pattern:
    store = EvidenceStore(run_id, generated_at)
    evd_id = store.register_market(ticker, snapshot, provider_name, health_status)
    evd_ids = store.register_news(ticker, news_events, provider_name)
    evd_ids = store.register_filings(ticker, filing_events, provider_name)
    manifest_path = store.write(output_dir)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.evidence_layer.evidence_ids import make_evidence_id
from src.schemas import (
    DataMode,
    EvidenceItem,
    EvidenceManifest,
    FilingEvent,
    MarketSnapshot,
    NewsEvent,
    SCHEMA_VERSION,
    SocialEvent,
    SourceTrust,
    SourceType,
)


class EvidenceStore:
    def __init__(self, run_id: str, generated_at: datetime) -> None:
        self.run_id = run_id
        self.generated_at = generated_at
        self._items: list[EvidenceItem] = []
        self._seen_ids: set[str] = set()

    def _add(self, item: EvidenceItem) -> str:
        if item.evidence_id not in self._seen_ids:
            self._items.append(item)
            self._seen_ids.add(item.evidence_id)
        return item.evidence_id

    def register_market(
        self,
        ticker: str,
        snapshot: MarketSnapshot,
        provider_name: str = "MockDataProvider",
        health_status: str = "ok",
    ) -> str:
        evd_id = make_evidence_id(
            source_type=SourceType.PRICE.value,
            source_name=provider_name,
            ticker=ticker,
            fetched_at=snapshot.fetched_at,
            url=None,
        )
        trust = SourceTrust.MOCK_ONLY if snapshot.data_mode == DataMode.MOCK else SourceTrust.RESEARCH_ONLY
        item = EvidenceItem(
            evidence_id=evd_id,
            ticker=ticker,
            source_type=SourceType.PRICE,
            source_name=provider_name,
            source_trust=trust,
            data_mode=snapshot.data_mode,
            fetched_at=snapshot.fetched_at,
            summary=(
                f"{ticker} 价格快照: last=${snapshot.last_price:.2f}, "
                f"mode={snapshot.data_mode.value}"
            ),
            provider_name=provider_name,
            provider_health_status=health_status,
        )
        return self._add(item)

    def register_news(
        self,
        ticker: str,
        events: list[NewsEvent],
        provider_name: str = "MockDataProvider",
        health_status: str = "ok",
    ) -> list[str]:
        ids: list[str] = []
        for ev in events:
            evd_id = make_evidence_id(
                source_type=SourceType.NEWS.value,
                source_name=ev.source,
                ticker=ticker,
                published_at=ev.published_at,
                headline=ev.headline,
                url=ev.evidence_url,
            )
            trust = SourceTrust.MOCK_ONLY if ev.data_mode == DataMode.MOCK else SourceTrust.MEDIUM
            item = EvidenceItem(
                evidence_id=evd_id,
                ticker=ticker,
                source_type=SourceType.NEWS,
                source_name=ev.source,
                source_trust=trust,
                data_mode=ev.data_mode,
                fetched_at=self.generated_at,
                published_at=ev.published_at,
                url=ev.evidence_url,
                summary=ev.headline[:120],
                provider_name=provider_name,
                provider_health_status=health_status,
            )
            ids.append(self._add(item))
        return ids

    def register_social(
        self,
        ticker: str,
        events: list[SocialEvent],
        provider_name: str = "MockDataProvider",
        health_status: str = "ok",
    ) -> list[str]:
        ids: list[str] = []
        for ev in events:
            evd_id = make_evidence_id(
                source_type=SourceType.SOCIAL.value,
                source_name=provider_name,
                ticker=ticker,
                published_at=ev.published_at,
                headline=ev.text_summary,
                url=ev.evidence_url,
            )
            trust = SourceTrust.MOCK_ONLY if ev.data_mode == DataMode.MOCK else SourceTrust.LOW
            item = EvidenceItem(
                evidence_id=evd_id,
                ticker=ticker,
                source_type=SourceType.SOCIAL,
                source_name=provider_name,
                source_trust=trust,
                data_mode=ev.data_mode,
                fetched_at=self.generated_at,
                published_at=ev.published_at,
                url=ev.evidence_url,
                summary=ev.text_summary[:120],
                provider_name=provider_name,
                provider_health_status=health_status,
            )
            ids.append(self._add(item))
        return ids

    def register_filings(
        self,
        ticker: str,
        events: list[FilingEvent],
        provider_name: str = "MockDataProvider",
        health_status: str = "ok",
    ) -> list[str]:
        ids: list[str] = []
        for ev in events:
            evd_id = make_evidence_id(
                source_type=SourceType.SEC.value,
                source_name=provider_name,
                ticker=ticker,
                published_at=ev.filed_at,
                form_type=ev.form_type,
                url=ev.evidence_url,
            )
            trust = SourceTrust.MOCK_ONLY if ev.data_mode == DataMode.MOCK else SourceTrust.HIGH
            item = EvidenceItem(
                evidence_id=evd_id,
                ticker=ticker,
                source_type=SourceType.SEC,
                source_name=provider_name,
                source_trust=trust,
                data_mode=ev.data_mode,
                fetched_at=self.generated_at,
                published_at=ev.filed_at,
                url=ev.evidence_url,
                summary=ev.summary[:120],
                provider_name=provider_name,
                provider_health_status=health_status,
            )
            ids.append(self._add(item))
        return ids

    def all_ids(self) -> list[str]:
        return [item.evidence_id for item in self._items]

    def items_for_ticker(self, ticker: str) -> list[EvidenceItem]:
        return [i for i in self._items if i.ticker == ticker.upper()]

    def write(self, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        manifest = EvidenceManifest(
            schema_version=SCHEMA_VERSION,
            run_id=self.run_id,
            generated_at=self.generated_at,
            evidence_items=self._items,
        )
        path = output_dir / "evidence_manifest.json"
        path.write_text(
            manifest.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return path
