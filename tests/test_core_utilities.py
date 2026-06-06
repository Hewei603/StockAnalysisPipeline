"""Tests for src/core/ utilities package."""
from __future__ import annotations

import os
import pytest


def test_constants_schema_version():
    from src.core.constants import SCHEMA_VERSION, APP_NAME, APP_VERSION
    assert SCHEMA_VERSION == "1.0.0-rc1"
    assert APP_NAME == "Cyborg-Quant-Pipeline"
    assert APP_VERSION == "1.0.0-rc1"


def test_clock_now_utc_returns_datetime():
    from src.core.clock import now_utc
    from datetime import datetime, timezone
    dt = now_utc()
    assert isinstance(dt, datetime)
    assert dt.tzinfo is not None


def test_clock_fixed_now_env(monkeypatch):
    monkeypatch.setenv("FIXED_NOW", "2026-01-15T20:00:00Z")
    from importlib import reload
    import src.core.clock as clk
    reload(clk)
    dt = clk.now_utc()
    assert dt.year == 2026
    assert dt.month == 1
    assert dt.day == 15


def test_clock_run_date_env(monkeypatch):
    monkeypatch.setenv("RUN_DATE", "2026-03-01")
    monkeypatch.delenv("FIXED_NOW", raising=False)
    from importlib import reload
    import src.core.clock as clk
    reload(clk)
    dt = clk.now_utc()
    assert dt.year == 2026
    assert dt.month == 3
    assert dt.day == 1


def test_errors_hierarchy():
    from src.core.errors import (
        CyborgQuantError, ConfigError, DataProviderError,
        EvidenceError, RiskEngineError, ApprovalError, PipelineError,
    )
    assert issubclass(ConfigError, CyborgQuantError)
    assert issubclass(DataProviderError, CyborgQuantError)
    assert issubclass(EvidenceError, CyborgQuantError)
    assert issubclass(RiskEngineError, CyborgQuantError)
    assert issubclass(ApprovalError, CyborgQuantError)
    assert issubclass(PipelineError, CyborgQuantError)


def test_paths_project_root():
    from src.core.paths import project_root, data_dir, outputs_dir, cache_dir, logs_dir
    from pathlib import Path
    root = project_root()
    assert root.exists()
    assert (root / "src").exists()
    assert data_dir() == root / "data"
    assert outputs_dir() == root / "data" / "outputs"
    assert cache_dir() == root / "data" / "cache"
    assert logs_dir() == root / "data" / "logs"


def test_hashing_sha256_hex():
    from src.core.hashing import sha256_hex, sha256_short, hash_dict
    h = sha256_hex("hello")
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)
    short = sha256_short("hello")
    assert len(short) == 8
    assert h.startswith(short)


def test_hashing_hash_dict_deterministic():
    from src.core.hashing import hash_dict
    d = {"b": 2, "a": 1}
    h1 = hash_dict(d)
    h2 = hash_dict({"a": 1, "b": 2})
    assert h1 == h2  # sort_keys=True


def test_serialization_to_json():
    from src.core.serialization import to_json
    from datetime import datetime, timezone
    from pathlib import Path
    result = to_json({"dt": datetime(2026, 1, 1, tzinfo=timezone.utc), "p": Path("/tmp/x")})
    assert "2026" in result
    # Path serialized as string — forward or backslash depending on OS
    assert "tmp" in result and "x" in result


def test_serialization_write_json(tmp_path):
    from src.core.serialization import write_json
    path = tmp_path / "test.json"
    write_json(path, {"key": "value"})
    assert path.exists()
    import json
    data = json.loads(path.read_text())
    assert data["key"] == "value"


def test_redaction_dict():
    from src.core.redaction import redact_dict, REDACTED
    d = {
        "api_key": "sk-secret",
        "webhook_url": "https://example.com/hook",
        "safe_field": "safe_value",
        "nested": {"token": "tok_abc", "other": "val"},
    }
    result = redact_dict(d)
    assert result["api_key"] == REDACTED
    assert result["webhook_url"] == REDACTED
    assert result["safe_field"] == "safe_value"
    assert result["nested"]["token"] == REDACTED
    assert result["nested"]["other"] == "val"


def test_redaction_str():
    from src.core.redaction import redact_str
    s = "api_key=sk-supersecret token=tok123"
    result = redact_str(s)
    assert "sk-supersecret" not in result
    assert "tok123" not in result
    assert "api_key" in result
    assert "token" in result
