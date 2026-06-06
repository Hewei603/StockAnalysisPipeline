"""Cache audit manifest builder.

Scans a FileCache directory and generates a CacheManifest recording:
- Which keys were cached
- Whether each entry is expired
- File paths and payload hashes
- Data mode and source trust per provider

The manifest is written to the run output dir as cache_manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.schemas import (
    CacheItem,
    CacheManifest,
    DataMode,
    SCHEMA_VERSION,
    SourceTrust,
)


def _hash_file(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def build_cache_manifest(
    run_id: str,
    generated_at: datetime,
    cache_entries: list[dict],
) -> CacheManifest:
    """Build a CacheManifest from a list of cache entry descriptors.

    Each descriptor dict should have:
      provider_name, provider_type, key, cache_dir, ttl_seconds,
      data_mode (DataMode), source_trust (SourceTrust)
    """
    from src.data_layer.cache import FileCache

    items: list[CacheItem] = []
    for entry in cache_entries:
        cache = FileCache(entry["cache_dir"], ttl_seconds=entry["ttl_seconds"])
        kh = cache._key_hash(entry["key"])
        data_path = cache._data_path(kh)
        meta_path = cache._meta_path(kh)

        exists = data_path.exists() and meta_path.exists()
        created_at: Optional[datetime] = None
        expires_at: Optional[datetime] = None
        is_expired = True
        payload_hash: Optional[str] = None
        payload_bytes: Optional[int] = None

        if exists:
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                ts = float(meta.get("cached_at", 0))
                created_at = datetime.fromtimestamp(ts, tz=timezone.utc)
                ttl = entry["ttl_seconds"]
                expires_at = datetime.fromtimestamp(ts + ttl, tz=timezone.utc)
                is_expired = (time.time() - ts) > ttl
            except (OSError, json.JSONDecodeError, ValueError):
                is_expired = True

            try:
                stat = data_path.stat()
                payload_bytes = stat.st_size
                payload_hash = _hash_file(data_path)
            except OSError:
                pass

        items.append(CacheItem(
            provider_name=entry["provider_name"],
            provider_type=entry["provider_type"],
            key=entry["key"],
            cache_path=str(data_path),
            exists=exists,
            created_at=created_at,
            expires_at=expires_at,
            ttl_seconds=entry["ttl_seconds"],
            is_expired=is_expired,
            data_mode=entry.get("data_mode", DataMode.MOCK),
            source_trust=entry.get("source_trust", SourceTrust.MOCK_ONLY),
            payload_hash=payload_hash,
            payload_bytes=payload_bytes,
        ))

    return CacheManifest(
        schema_version=SCHEMA_VERSION,
        run_id=run_id,
        generated_at=generated_at,
        cache_items=items,
    )


def write_cache_manifest(manifest: CacheManifest, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "cache_manifest.json"
    path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return path
