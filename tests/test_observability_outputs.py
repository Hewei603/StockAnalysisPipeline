"""Tests for observability outputs (metrics.json and health.json)."""
from __future__ import annotations

import json
import pytest
from pathlib import Path
from datetime import datetime, timezone


def _run_pipeline_to_result():
    """Run pipeline and return DailyRunResult."""
    import os
    os.environ.setdefault("FIXED_NOW", "2026-06-05T10:00:00Z")
    from pathlib import Path
    csv = str(Path(__file__).parent.parent / "data" / "sample_account" / "sample_margin_account.csv")
    from src.main import run_pipeline
    return run_pipeline(csv)


def test_metrics_json_generated():
    result = _run_pipeline_to_result()
    assert result.metrics_path is not None
    mp = Path(result.metrics_path)
    assert mp.exists()


def test_metrics_json_valid_structure():
    result = _run_pipeline_to_result()
    data = json.loads(Path(result.metrics_path).read_text())
    assert "schema_version" in data
    assert "run_id" in data
    assert "tickers_analyzed" in data
    assert data["tickers_analyzed"] >= 0
    assert "plans_executable_count" in data
    assert data["plans_executable_count"] == 0  # Always 0 in MVP
    assert "run_duration_seconds" in data


def test_health_json_generated():
    result = _run_pipeline_to_result()
    assert result.health_path is not None
    hp = Path(result.health_path)
    assert hp.exists()


def test_health_json_valid_structure():
    result = _run_pipeline_to_result()
    data = json.loads(Path(result.health_path).read_text())
    assert "schema_version" in data
    assert "run_id" in data
    assert data["config_health"] == "ok"
    assert data["risk_health"] == "ok"
    assert data["execution_health"] == "ok"


def test_metrics_collect():
    from src.observability_layer.metrics import collect_metrics
    from src.schemas import DataMode, DailyRunResult
    result = _run_pipeline_to_result()
    metrics = collect_metrics(result, run_duration_seconds=1.5)
    assert metrics["schema_version"] == "1.0.0-rc1"
    assert metrics["run_duration_seconds"] == 1.5
    assert metrics["plans_executable_count"] == 0


def test_health_collect():
    from src.observability_layer.health import collect_health
    result = _run_pipeline_to_result()
    health = collect_health(result)
    assert health["config_health"] == "ok"
    assert "provider_health" in health
