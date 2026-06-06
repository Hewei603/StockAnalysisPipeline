"""Run replayer for Cyborg-Quant-Pipeline.

Loads multiple daily_run_result.json files from a directory.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.schemas import DailyRunResult


def load_run_results(directory: Path) -> list[DailyRunResult]:
    """Load all daily_run_result.json files from a directory tree."""
    results: list[DailyRunResult] = []
    for json_file in sorted(directory.rglob("daily_run_result.json")):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            results.append(DailyRunResult.model_validate(data))
        except Exception:
            pass
    return results


def load_decision_journals(directory: Path) -> list[dict]:
    """Load all decision_journal.jsonl entries from a directory tree."""
    entries: list[dict] = []
    for jl_file in sorted(directory.rglob("decision_journal.jsonl")):
        try:
            for line in jl_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
        except Exception:
            pass
    return entries
