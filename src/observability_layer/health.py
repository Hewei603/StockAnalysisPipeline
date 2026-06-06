"""Health check writing for Cyborg-Quant-Pipeline."""
from __future__ import annotations

import json
from pathlib import Path

from src.core.constants import SCHEMA_VERSION
from src.schemas import DailyRunResult


def collect_health(result: DailyRunResult) -> dict:
    """Collect health status from a DailyRunResult."""
    provider_ok = all(ph.status == "ok" for ph in result.provider_health) if result.provider_health else True
    evidence_ok = all(len(p.evidence_ids) > 0 for p in result.research_packets) if result.research_packets else True

    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": result.run_id,
        "config_health": "ok",
        "provider_health": "ok" if provider_ok else "degraded",
        "evidence_health": "ok" if evidence_ok else "degraded",
        "risk_health": "ok",
        "notification_health": "ok",
        "execution_health": "ok",
    }


def write_health(health: dict, output_dir: Path) -> Path:
    """Write health.json to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "health.json"
    path.write_text(json.dumps(health, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
