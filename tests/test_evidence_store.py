"""Tests for EvidenceStore and evidence ID generation."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.evidence_layer.evidence_ids import make_evidence_id
from src.evidence_layer.evidence_store import EvidenceStore
from src.schemas import DataMode, FilingEvent, MarketSnapshot, NewsEvent, SocialEvent, SourceType


_NOW = datetime(2026, 6, 4, 20, 0, 0, tzinfo=timezone.utc)


def _snapshot(ticker: str = "TSLA") -> MarketSnapshot:
    return MarketSnapshot(
        ticker=ticker, last_price=250.0,
        data_mode=DataMode.MOCK, fetched_at=_NOW,
    )


def _news(ticker: str = "TSLA") -> list[NewsEvent]:
    return [NewsEvent(
        ticker=ticker, headline="Test headline",
        summary="summary", source="MockSource",
        published_at=_NOW, importance_score=0.7,
        sentiment_score=0.4, data_mode=DataMode.MOCK,
    )]


def _filings(ticker: str = "TSLA") -> list[FilingEvent]:
    return [FilingEvent(
        ticker=ticker, form_type="10-K", filed_at=_NOW,
        summary="Annual report", risk_flags=[], data_mode=DataMode.MOCK,
    )]


# ── Evidence ID tests ─────────────────────────────────────────────────────────

def test_evidence_id_format():
    eid = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    assert eid.startswith("EVD-")
    assert len(eid) == 12  # "EVD-" + 8 hex chars


def test_evidence_id_deterministic():
    id1 = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    id2 = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    assert id1 == id2


def test_evidence_id_different_tickers():
    id_tsla = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    id_nvda = make_evidence_id("PRICE", "MockProvider", "NVDA", fetched_at=_NOW)
    assert id_tsla != id_nvda


def test_evidence_id_different_source_types():
    id_price = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    id_news = make_evidence_id("NEWS", "MockProvider", "TSLA", fetched_at=_NOW)
    assert id_price != id_news


def test_evidence_id_case_insensitive_ticker():
    id_upper = make_evidence_id("PRICE", "MockProvider", "TSLA", fetched_at=_NOW)
    id_lower = make_evidence_id("PRICE", "MockProvider", "tsla", fetched_at=_NOW)
    assert id_upper == id_lower


# ── EvidenceStore tests ───────────────────────────────────────────────────────

def test_store_register_market():
    store = EvidenceStore("run-1", _NOW)
    eid = store.register_market("TSLA", _snapshot(), "MockDataProvider")
    assert eid.startswith("EVD-")
    assert len(store._items) == 1


def test_store_register_news():
    store = EvidenceStore("run-1", _NOW)
    eids = store.register_news("TSLA", _news(), "MockDataProvider")
    assert len(eids) == 1
    assert eids[0].startswith("EVD-")


def test_store_register_filings():
    store = EvidenceStore("run-1", _NOW)
    eids = store.register_filings("TSLA", _filings(), "MockDataProvider")
    assert len(eids) == 1


def test_store_no_duplicates():
    store = EvidenceStore("run-1", _NOW)
    eid1 = store.register_market("TSLA", _snapshot(), "MockDataProvider")
    eid2 = store.register_market("TSLA", _snapshot(), "MockDataProvider")
    assert eid1 == eid2
    assert len(store._items) == 1  # deduped


def test_store_items_for_ticker():
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot("TSLA"), "MockDataProvider")
    store.register_market("NVDA", _snapshot("NVDA"), "MockDataProvider")
    items = store.items_for_ticker("TSLA")
    assert all(i.ticker == "TSLA" for i in items)
    assert len(items) == 1


def test_store_write_creates_file(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    path = store.write(tmp_path)
    assert path.exists()
    assert path.name == "evidence_manifest.json"


def test_evidence_manifest_schema_version(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    path = store.write(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0.0-rc1"


def test_evidence_manifest_run_id(tmp_path):
    store = EvidenceStore("run-test-123", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    path = store.write(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["run_id"] == "run-test-123"


def test_evidence_manifest_items_present(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    store.register_news("TSLA", _news(), "MockDataProvider")
    path = store.write(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert len(data["evidence_items"]) == 2


def test_evidence_manifest_utf8(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    path = store.write(tmp_path)
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    assert "evidence_items" in text


def test_evidence_manifest_no_secrets(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot(), "MockDataProvider")
    path = store.write(tmp_path)
    content = path.read_text(encoding="utf-8").lower()
    for secret_key in ["password", "secret", "token", "credential", "api_key"]:
        assert secret_key not in content


def test_all_ids_returns_unique(tmp_path):
    store = EvidenceStore("run-1", _NOW)
    store.register_market("TSLA", _snapshot("TSLA"), "MockDataProvider")
    store.register_market("NVDA", _snapshot("NVDA"), "MockDataProvider")
    store.register_news("TSLA", _news("TSLA"), "MockDataProvider")
    ids = store.all_ids()
    assert len(ids) == len(set(ids))
