"""External repository path detection.

Handles both canonical names (OpenClaw, TradingAgents) and archive names
(openclaw-main, TradingAgents-main), so the code works regardless of how
the user unzipped or cloned the repos.

No imports from external repos are performed here — this module is read-only
inspection only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# Candidate folder names to search for, ordered by preference
_OPENCLAW_CANDIDATES = ["OpenClaw", "openclaw-main", "openclaw"]
_TRADINGAGENTS_CANDIDATES = ["TradingAgents", "TradingAgents-main", "tradingagents"]

_PROJECT_ROOT = Path(__file__).parent.parent
_EXTERNAL_ROOT = _PROJECT_ROOT / "external"


@dataclass
class ExternalRepoInfo:
    canonical_name: str        # "OpenClaw" or "TradingAgents"
    detected_path: Optional[Path]  # actual resolved path, or None if not found
    detected_name: Optional[str]   # actual folder name found
    language: str
    description: str
    key_notes: list[str] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return self.detected_path is not None and self.detected_path.is_dir()


def _find_dir(candidates: list[str], external_root: Path) -> tuple[Optional[Path], Optional[str]]:
    for name in candidates:
        p = external_root / name
        if p.is_dir():
            return p, name
    return None, None


def detect_external_repos(project_root: Optional[Path] = None) -> dict[str, ExternalRepoInfo]:
    """Detect both external repos and return info objects.

    Works regardless of whether repos are named:
      OpenClaw / openclaw-main
      TradingAgents / TradingAgents-main

    External repos are optional — if absent, found=False is returned, not an error.
    Pass project_root to override the default (useful for testing).
    """
    external_root = (project_root if project_root is not None else _PROJECT_ROOT) / "external"
    oc_path, oc_name = _find_dir(_OPENCLAW_CANDIDATES, external_root)
    ta_path, ta_name = _find_dir(_TRADINGAGENTS_CANDIDATES, external_root)

    openclaw = ExternalRepoInfo(
        canonical_name="OpenClaw",
        detected_path=oc_path,
        detected_name=oc_name,
        language="TypeScript/Node.js",
        description="Multi-channel AI gateway (Slack, Discord, Feishu, WeChat, Telegram, …)",
        key_notes=[
            "Not imported in MVP — TypeScript ecosystem, requires Node.js + pnpm",
            "Reference only: notification/channel/gateway design patterns",
            "Future: run as sidecar, POST card_payload.json to its REST endpoint",
        ],
    )

    tradingagents = ExternalRepoInfo(
        canonical_name="TradingAgents",
        detected_path=ta_path,
        detected_name=ta_name,
        language="Python (LangGraph)",
        description="Multi-agent LLM trading framework with bull/bear debate and risk debate",
        key_notes=[
            "Not imported in MVP — requires LangGraph, LLM API keys, live data sources",
            "Reference only: bull/bear debate architecture patterns",
            "MockDebateAdapter replicates the debate structure deterministically",
            "TradingAgentsAdapter will delegate here when keys are available",
        ],
    )

    return {"OpenClaw": openclaw, "TradingAgents": tradingagents}


def get_openclaw_path() -> Optional[Path]:
    path, _ = _find_dir(_OPENCLAW_CANDIDATES, _EXTERNAL_ROOT)
    return path


def get_tradingagents_path() -> Optional[Path]:
    path, _ = _find_dir(_TRADINGAGENTS_CANDIDATES, _EXTERNAL_ROOT)
    return path


def verify_external_unmodified() -> dict[str, bool]:
    """Check that external repo directories exist and were not modified by us.

    Returns a dict mapping canonical name → True if directory exists (not modified
    check is advisory — we rely on developer discipline and git diff).
    """
    repos = detect_external_repos()
    return {name: info.found for name, info in repos.items()}
