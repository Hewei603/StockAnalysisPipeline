"""Tests for file-based TTL cache."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from src.data_layer.cache import FileCache


@pytest.fixture
def cache(tmp_path):
    return FileCache(tmp_path / "cache", ttl_seconds=60)


def test_miss_returns_none(cache):
    assert cache.get("nonexistent") is None


def test_set_then_get(cache):
    cache.set("key1", '{"value": 42}', source_name="test")
    result = cache.get("key1")
    assert result == '{"value": 42}'


def test_has_returns_true_after_set(cache):
    cache.set("mykey", "payload")
    assert cache.has("mykey") is True


def test_has_returns_false_for_missing(cache):
    assert cache.has("doesnotexist") is False


def test_expired_returns_none(tmp_path):
    c = FileCache(tmp_path / "short", ttl_seconds=1)
    c.set("expkey", "data")
    # Manually backdate the meta file to simulate expiry
    kh = c._key_hash("expkey")
    meta_path = c._meta_path(kh)
    meta = json.loads(meta_path.read_text())
    meta["cached_at"] = time.time() - 100  # 100 seconds ago
    meta_path.write_text(json.dumps(meta))
    assert c.get("expkey", ttl_seconds=1) is None


def test_not_expired_within_ttl(tmp_path):
    c = FileCache(tmp_path / "fresh", ttl_seconds=3600)
    c.set("freshkey", "freshdata")
    assert c.get("freshkey", ttl_seconds=3600) == "freshdata"


def test_invalidate_removes_entry(cache):
    cache.set("k", "v")
    cache.invalidate("k")
    assert cache.get("k") is None


def test_set_returns_path(cache):
    p = cache.set("k2", "v2")
    assert isinstance(p, Path)
    assert p.exists()


def test_different_keys_dont_collide(cache):
    cache.set("alpha", "AAA")
    cache.set("beta", "BBB")
    assert cache.get("alpha") == "AAA"
    assert cache.get("beta") == "BBB"


def test_clear_expired_removes_stale(tmp_path):
    c = FileCache(tmp_path / "c", ttl_seconds=1)
    c.set("stale", "data")
    kh = c._key_hash("stale")
    meta_path = c._meta_path(kh)
    meta = json.loads(meta_path.read_text())
    meta["cached_at"] = time.time() - 3600
    meta_path.write_text(json.dumps(meta))
    removed = c.clear_expired(ttl_seconds=1)
    assert removed == 1
    assert c.get("stale") is None


def test_cache_dir_created_automatically(tmp_path):
    subdir = tmp_path / "deep" / "nested" / "cache"
    c = FileCache(subdir)
    assert subdir.exists()
