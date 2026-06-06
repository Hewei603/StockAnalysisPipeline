"""Tests for cache manifest builder."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.data_layer.cache_manifest import build_cache_manifest, write_cache_manifest
from src.schemas import DataMode, SourceTrust

_NOW = datetime(2026, 6, 4, 20, 0, 0, tzinfo=timezone.utc)


def test_build_empty_manifest():
    manifest = build_cache_manifest("run-1", _NOW, [])
    assert manifest.run_id == "run-1"
    assert manifest.cache_items == []


def test_manifest_schema_version():
    manifest = build_cache_manifest("run-1", _NOW, [])
    assert manifest.schema_version == "1.0.0-rc1"


def test_write_creates_file(tmp_path):
    manifest = build_cache_manifest("run-1", _NOW, [])
    path = write_cache_manifest(manifest, tmp_path)
    assert path.exists()
    assert path.name == "cache_manifest.json"


def test_written_json_valid(tmp_path):
    manifest = build_cache_manifest("run-1", _NOW, [])
    path = write_cache_manifest(manifest, tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "schema_version" in data
    assert "cache_items" in data


def test_cache_item_missing_file(tmp_path):
    """A cache entry with no backing file should have exists=False, is_expired=True."""
    entries = [{
        "provider_name": "SecEdgarProvider",
        "provider_type": "SEC",
        "key": "sec:company_tickers",
        "cache_dir": str(tmp_path / "sec"),
        "ttl_seconds": 86400,
        "data_mode": DataMode.LIVE,
        "source_trust": SourceTrust.HIGH,
    }]
    manifest = build_cache_manifest("run-1", _NOW, entries)
    assert len(manifest.cache_items) == 1
    item = manifest.cache_items[0]
    assert item.exists is False
    assert item.is_expired is True


def test_cache_item_valid_file(tmp_path):
    """A fresh cache entry should have exists=True, is_expired=False."""
    from src.data_layer.cache import FileCache
    cache = FileCache(tmp_path / "sec", ttl_seconds=86400)
    cache.set("sec:company_tickers", '{"test": 1}', source_name="SEC EDGAR")

    entries = [{
        "provider_name": "SecEdgarProvider",
        "provider_type": "SEC",
        "key": "sec:company_tickers",
        "cache_dir": str(tmp_path / "sec"),
        "ttl_seconds": 86400,
        "data_mode": DataMode.LIVE,
        "source_trust": SourceTrust.HIGH,
    }]
    manifest = build_cache_manifest("run-1", _NOW, entries)
    item = manifest.cache_items[0]
    assert item.exists is True
    assert item.is_expired is False
    assert item.payload_hash is not None


def test_expired_cache_detected(tmp_path):
    """A cache entry past its TTL should be marked is_expired=True."""
    from src.data_layer.cache import FileCache
    import json as _json

    cache = FileCache(tmp_path / "sec", ttl_seconds=1)
    cache.set("sec:stale", '{"data": "old"}', source_name="SEC EDGAR")

    # Backdate the meta to simulate expiry
    kh = cache._key_hash("sec:stale")
    meta_path = cache._meta_path(kh)
    meta = _json.loads(meta_path.read_text())
    meta["cached_at"] = time.time() - 3600  # 1 hour ago
    meta_path.write_text(_json.dumps(meta))

    entries = [{
        "provider_name": "SecEdgarProvider",
        "provider_type": "SEC",
        "key": "sec:stale",
        "cache_dir": str(tmp_path / "sec"),
        "ttl_seconds": 1,
        "data_mode": DataMode.LIVE,
        "source_trust": SourceTrust.HIGH,
    }]
    manifest = build_cache_manifest("run-1", _NOW, entries)
    item = manifest.cache_items[0]
    assert item.is_expired is True


def test_cache_manifest_utf8(tmp_path):
    manifest = build_cache_manifest("run-1", _NOW, [])
    path = write_cache_manifest(manifest, tmp_path)
    raw = path.read_bytes()
    raw.decode("utf-8")  # must not raise


def test_manifest_no_full_payload_embedded(tmp_path):
    """Cache manifest must not embed full cached payloads."""
    from src.data_layer.cache import FileCache

    big_payload = "x" * 10000
    cache = FileCache(tmp_path / "sec", ttl_seconds=86400)
    cache.set("sec:big", big_payload)

    entries = [{
        "provider_name": "SecEdgarProvider",
        "provider_type": "SEC",
        "key": "sec:big",
        "cache_dir": str(tmp_path / "sec"),
        "ttl_seconds": 86400,
        "data_mode": DataMode.LIVE,
        "source_trust": SourceTrust.HIGH,
    }]
    manifest = build_cache_manifest("run-1", _NOW, entries)
    path = write_cache_manifest(manifest, tmp_path)
    content = path.read_text(encoding="utf-8")
    # The 10000-char payload must NOT be embedded
    assert "x" * 100 not in content
