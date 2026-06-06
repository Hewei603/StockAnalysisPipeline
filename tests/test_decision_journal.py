"""Tests for decision_journal.jsonl generation."""
from __future__ import annotations

import json
import pytest
from pathlib import Path


def _run_pipeline_to_result():
    import os
    os.environ.setdefault("FIXED_NOW", "2026-06-05T10:00:00Z")
    csv = str(Path(__file__).parent.parent / "data" / "sample_account" / "sample_margin_account.csv")
    from src.main import run_pipeline
    return run_pipeline(csv)


def test_decision_journal_generated():
    result = _run_pipeline_to_result()
    assert result.decision_journal_path is not None
    djp = Path(result.decision_journal_path)
    assert djp.exists()
    assert djp.suffix == ".jsonl"


def test_decision_journal_parseable():
    result = _run_pipeline_to_result()
    djp = Path(result.decision_journal_path)
    lines = [line.strip() for line in djp.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) > 0
    for line in lines:
        entry = json.loads(line)
        assert "run_id" in entry
        assert "ticker" in entry
        assert "ai_action" in entry
        assert "risk_action" in entry
        assert "executable" in entry
        assert entry["executable"] is False  # Always False in MVP


def test_decision_journal_has_correct_fields():
    result = _run_pipeline_to_result()
    djp = Path(result.decision_journal_path)
    lines = [line.strip() for line in djp.read_text(encoding="utf-8").splitlines() if line.strip()]
    entry = json.loads(lines[0])
    required_fields = {
        "run_id", "generated_at", "ticker", "ai_action", "risk_action",
        "confidence", "data_quality_score", "evidence_ids", "hard_blocks",
        "original_notional", "risk_adjusted_notional", "executable",
    }
    assert required_fields.issubset(set(entry.keys()))


def test_write_decision_journal_standalone(tmp_path):
    result = _run_pipeline_to_result()
    from src.backtest_layer.decision_journal import write_decision_journal
    path = write_decision_journal(result, tmp_path)
    assert path.exists()
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) == len(result.research_packets)
