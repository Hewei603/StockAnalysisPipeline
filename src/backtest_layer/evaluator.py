"""Evaluator for Cyborg-Quant-Pipeline.

Loads multiple decision journals and produces evaluation_summary.json.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.backtest_layer.run_replayer import load_decision_journals
from src.core.constants import SCHEMA_VERSION


def evaluate(journals_dir: Path, output_dir: Optional[Path] = None) -> dict:
    """Evaluate decision journals and return summary dict."""
    entries = load_decision_journals(journals_dir)

    if output_dir is None:
        output_dir = journals_dir.parent.parent / "evaluation"

    if not entries:
        summary = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_decisions": 0,
            "tickers": {},
            "actions_distribution": {},
            "avg_confidence": 0.0,
            "avg_data_quality": 0.0,
            "executable_count": 0,
            "blocked_count": 0,
        }
    else:
        action_counts: dict[str, int] = defaultdict(int)
        ticker_counts: dict[str, int] = defaultdict(int)
        total_confidence = 0.0
        total_dq = 0.0
        executable_count = 0
        blocked_count = 0

        for e in entries:
            action_counts[e.get("risk_action", "UNKNOWN")] += 1
            ticker_counts[e.get("ticker", "?")] += 1
            total_confidence += float(e.get("confidence", 0.0))
            total_dq += float(e.get("data_quality_score", 0.0))
            if e.get("executable", False):
                executable_count += 1
            if e.get("hard_blocks"):
                blocked_count += 1

        n = len(entries)
        summary = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_decisions": n,
            "tickers": dict(ticker_counts),
            "actions_distribution": dict(action_counts),
            "avg_confidence": round(total_confidence / n, 4),
            "avg_data_quality": round(total_dq / n, 4),
            "executable_count": executable_count,
            "blocked_count": blocked_count,
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / "evaluation_summary.json"
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary
