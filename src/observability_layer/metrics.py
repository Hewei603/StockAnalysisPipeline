"""Metrics collection and writing for Cyborg-Quant-Pipeline."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

from src.core.constants import SCHEMA_VERSION
from src.schemas import DailyRunResult


def collect_metrics(
    result: DailyRunResult,
    run_duration_seconds: float = 0.0,
    reasoning_adapter_name: str = "MockDebateAdapter",
    errors_count: int = 0,
) -> dict:
    """Collect run metrics from a DailyRunResult."""
    provider_degraded = sum(
        1 for ph in result.provider_health if ph.status != "ok"
    )
    cache_hit = sum(1 for ph in result.provider_health if ph.cache_hit)
    evidence_count = sum(len(p.evidence_ids) for p in result.research_packets)
    plans_blocked = sum(1 for p in result.risk_plans if p.hard_blocks)
    plans_executable = sum(1 for p in result.risk_plans if p.executable)

    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": result.run_id,
        "tickers_analyzed": len(result.research_packets),
        "candidates_count": len(result.candidates),
        "provider_count": len(result.provider_health),
        "provider_degraded_count": provider_degraded,
        "cache_hit_count": cache_hit,
        "cache_expired_count": 0,
        "evidence_count": evidence_count,
        "plans_blocked_count": plans_blocked,
        "plans_executable_count": plans_executable,
        "reasoning_adapter_name": reasoning_adapter_name,
        "run_duration_seconds": round(run_duration_seconds, 3),
        "errors_count": errors_count,
    }


def write_metrics(metrics: dict, output_dir: Path) -> Path:
    """Write metrics.json to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "metrics.json"
    path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
