"""File-based TTL cache for data provider responses.

Stores serialized data as JSON files under a configurable directory.
Cache misses (expired or absent) return None; callers are responsible
for fetching and storing the fresh data.

Design:
- Key = sha256(cache_key_str) to avoid filesystem unsafe characters
- Metadata file (<key>.meta.json) stores: cached_at, ttl_seconds, source_name
- Data file (<key>.data.json) stores the raw payload string
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Optional


class FileCache:
    """Simple file-based TTL cache.

    All reads/writes are synchronous. Thread-safety is not guaranteed — use
    a single process per cache directory.
    """

    def __init__(self, cache_dir: str | Path, ttl_seconds: int = 86400) -> None:
        self.cache_dir = Path(cache_dir)
        self.default_ttl = ttl_seconds
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_hash(self, key: str) -> str:
        return hashlib.sha256(key.encode()).hexdigest()

    def _data_path(self, key_hash: str) -> Path:
        return self.cache_dir / f"{key_hash}.data.json"

    def _meta_path(self, key_hash: str) -> Path:
        return self.cache_dir / f"{key_hash}.meta.json"

    def get(self, key: str, ttl_seconds: Optional[int] = None) -> Optional[str]:
        """Return cached payload string, or None if absent/expired."""
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        kh = self._key_hash(key)
        meta_path = self._meta_path(kh)
        data_path = self._data_path(kh)

        if not meta_path.exists() or not data_path.exists():
            return None

        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            cached_at = float(meta.get("cached_at", 0))
            age = time.time() - cached_at
            if age > ttl:
                return None  # expired
            return data_path.read_text(encoding="utf-8")
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            return None

    def set(self, key: str, payload: str, source_name: str = "") -> Path:
        """Store payload and return the data file path."""
        kh = self._key_hash(key)
        meta = {
            "key": key,
            "source_name": source_name,
            "cached_at": time.time(),
            "ttl_seconds": self.default_ttl,
        }
        self._meta_path(kh).write_text(json.dumps(meta), encoding="utf-8")
        data_path = self._data_path(kh)
        data_path.write_text(payload, encoding="utf-8")
        return data_path

    def has(self, key: str, ttl_seconds: Optional[int] = None) -> bool:
        return self.get(key, ttl_seconds) is not None

    def invalidate(self, key: str) -> None:
        """Delete cache entry for key."""
        kh = self._key_hash(key)
        for path in (self._meta_path(kh), self._data_path(kh)):
            if path.exists():
                path.unlink(missing_ok=True)

    def clear_expired(self, ttl_seconds: Optional[int] = None) -> int:
        """Delete all expired entries; return count removed."""
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        removed = 0
        for meta_path in self.cache_dir.glob("*.meta.json"):
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                age = time.time() - float(meta.get("cached_at", 0))
                if age > ttl:
                    kh = meta_path.stem.replace(".meta", "")
                    self._data_path(kh).unlink(missing_ok=True)
                    meta_path.unlink(missing_ok=True)
                    removed += 1
            except (OSError, json.JSONDecodeError, KeyError, TypeError):
                pass
        return removed
