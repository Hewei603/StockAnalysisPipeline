"""Tests for the run evaluator."""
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


def test_evaluator_empty_dir(tmp_path):
    """Evaluator on empty directory returns zero-count summary."""
    from src.backtest_layer.evaluator import evaluate
    summary = evaluate(tmp_path, output_dir=tmp_path / "eval")
    assert summary["total_decisions"] == 0
    assert "schema_version" in summary


def test_evaluator_with_journals(tmp_path):
    """Evaluator with real journals produces populated summary."""
    result = _run_pipeline_to_result()
    # Copy journal to tmp
    import shutil
    shutil.copy(result.decision_journal_path, tmp_path / "decision_journal.jsonl")
    from src.backtest_layer.evaluator import evaluate
    summary = evaluate(tmp_path, output_dir=tmp_path / "eval")
    assert summary["total_decisions"] > 0
    assert "actions_distribution" in summary
    assert summary["executable_count"] == 0  # All False in MVP


def test_evaluator_writes_summary_file(tmp_path):
    """Evaluator writes evaluation_summary.json."""
    result = _run_pipeline_to_result()
    import shutil
    shutil.copy(result.decision_journal_path, tmp_path / "decision_journal.jsonl")
    from src.backtest_layer.evaluator import evaluate
    eval_dir = tmp_path / "eval"
    evaluate(tmp_path, output_dir=eval_dir)
    summary_file = eval_dir / "evaluation_summary.json"
    assert summary_file.exists()
    data = json.loads(summary_file.read_text())
    assert "total_decisions" in data


def test_run_replayer_loads_results(tmp_path):
    """run_replayer.load_run_results can load daily_run_result.json files."""
    result = _run_pipeline_to_result()
    import shutil
    shutil.copy(
        Path(result.report_markdown_path).parent / "daily_run_result.json",
        tmp_path / "daily_run_result.json",
    )
    from src.backtest_layer.run_replayer import load_run_results
    results = load_run_results(tmp_path)
    assert len(results) == 1
    assert results[0].run_id == result.run_id
