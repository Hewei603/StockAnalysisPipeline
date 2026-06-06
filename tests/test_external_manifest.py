"""Tests for external manifest builder."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.external_manifest import build_external_manifest, verify_manifest


def test_build_external_manifest_creates_file(tmp_path):
    out = tmp_path / "manifest.json"
    result_path = build_external_manifest(out)
    assert result_path == out
    assert out.exists()


def test_manifest_is_valid_json(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert "schema_version" in parsed
    assert "generated_at" in parsed
    assert "repos" in parsed


def test_manifest_schema_version(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert parsed["schema_version"] == "0.2.0"


def test_manifest_repos_is_dict(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(parsed["repos"], dict)


def test_manifest_does_not_raise_on_missing_external(tmp_path, monkeypatch):
    """Should produce an empty repos dict if external/ doesn't exist."""
    import src.external_manifest as em_mod
    monkeypatch.setattr(em_mod, "_EXTERNAL_DIR", tmp_path / "nonexistent_external")
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    parsed = json.loads(out.read_text(encoding="utf-8"))
    assert parsed["repos"] == {}


def test_verify_manifest_returns_dict(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    result = verify_manifest(out)
    assert isinstance(result, dict)


def test_verify_manifest_missing_file_returns_empty(tmp_path):
    result = verify_manifest(tmp_path / "nonexistent.json")
    assert result == {}


def test_verify_manifest_unchanged_repos(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    result = verify_manifest(out)
    # All repos should be unchanged immediately after building
    for v in result.values():
        assert v is True, f"Repo falsely reported as modified: {result}"


def test_manifest_utf8_output(tmp_path):
    out = tmp_path / "manifest.json"
    build_external_manifest(out)
    raw = out.read_bytes()
    # Must be decodable as UTF-8
    raw.decode("utf-8")
