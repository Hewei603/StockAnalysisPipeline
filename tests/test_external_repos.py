"""Tests for external repo detection utility."""
from __future__ import annotations

from pathlib import Path

from src.external_repos import (
    detect_external_repos,
    get_openclaw_path,
    get_tradingagents_path,
    verify_external_unmodified,
)


def test_detect_returns_both_canonical_names():
    repos = detect_external_repos()
    assert "OpenClaw" in repos
    assert "TradingAgents" in repos


def test_missing_external_repos_are_allowed(tmp_path):
    """External repos are optional — absence returns found=False, not an error."""
    repos = detect_external_repos(project_root=tmp_path)
    assert "OpenClaw" in repos
    assert "TradingAgents" in repos
    assert repos["OpenClaw"].found is False
    assert repos["TradingAgents"].found is False


def test_detects_external_repo_variants(tmp_path):
    """Variant folder names (e.g. openclaw-main) are detected correctly."""
    (tmp_path / "external" / "openclaw-main").mkdir(parents=True)
    (tmp_path / "external" / "TradingAgents-main").mkdir(parents=True)
    repos = detect_external_repos(project_root=tmp_path)
    assert repos["OpenClaw"].found is True
    assert repos["TradingAgents"].found is True


def test_openclaw_canonical_name():
    repos = detect_external_repos()
    assert repos["OpenClaw"].canonical_name == "OpenClaw"


def test_tradingagents_canonical_name():
    repos = detect_external_repos()
    assert repos["TradingAgents"].canonical_name == "TradingAgents"


def test_openclaw_language():
    repos = detect_external_repos()
    assert "TypeScript" in repos["OpenClaw"].language


def test_tradingagents_language():
    repos = detect_external_repos()
    assert "Python" in repos["TradingAgents"].language


def test_helper_functions_return_path_or_none():
    oc = get_openclaw_path()
    ta = get_tradingagents_path()
    # Both should be Path objects (found) or None (not found) — no exceptions
    assert oc is None or isinstance(oc, Path)
    assert ta is None or isinstance(ta, Path)


def test_verify_external_unmodified_returns_dict():
    result = verify_external_unmodified()
    assert isinstance(result, dict)
    assert "OpenClaw" in result
    assert "TradingAgents" in result
    # Values are booleans
    for v in result.values():
        assert isinstance(v, bool)


def test_detected_path_not_inside_src():
    """Detected external paths must NOT be inside src/ — they are reference-only."""
    repos = detect_external_repos()
    src = Path(__file__).parent.parent / "src"
    for info in repos.values():
        if info.detected_path:
            assert not str(info.detected_path).startswith(str(src)), (
                f"{info.canonical_name} detected inside src/ — should be in external/"
            )


def test_external_not_in_sys_path():
    """The external/ directory itself should not be on sys.path."""
    import sys
    external_root = str(Path(__file__).parent.parent / "external")
    for entry in sys.path:
        assert not entry.startswith(external_root), (
            f"external/ is on sys.path ({entry}), which could cause import side effects"
        )
