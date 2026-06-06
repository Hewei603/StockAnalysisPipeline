"""Decision journal writer for Cyborg-Quant-Pipeline.

Writes decision_journal.jsonl to run output directory.
One line per ticker per run.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from src.schemas import DailyRunResult


def write_decision_journal(result: DailyRunResult, output_dir: Path) -> Path:
    """Write decision_journal.jsonl to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    journal_path = output_dir / "decision_journal.jsonl"

    plan_map = {p.ticker: p for p in result.risk_plans}
    signal_map = {s.ticker: s for s in result.debate_signals}

    entries: list[dict] = []
    for packet in result.research_packets:
        ticker = packet.ticker
        plan = plan_map.get(ticker)
        signal = signal_map.get(ticker)

        entry = {
            "run_id": result.run_id,
            "generated_at": result.generated_at.isoformat(),
            "ticker": ticker,
            "ai_action": signal.action.value if signal else "UNKNOWN",
            "risk_action": plan.final_action.value if plan else "UNKNOWN",
            "confidence": signal.confidence if signal else 0.0,
            "data_quality_score": packet.data_quality_score,
            "evidence_ids": packet.evidence_ids,
            "hard_blocks": plan.hard_blocks if plan else [],
            "original_notional": plan.original_notional if plan else 0.0,
            "risk_adjusted_notional": plan.risk_adjusted_notional if plan else 0.0,
            "executable": plan.executable if plan else False,
        }
        entries.append(entry)

    lines = [json.dumps(e, ensure_ascii=False) for e in entries]
    journal_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return journal_path
