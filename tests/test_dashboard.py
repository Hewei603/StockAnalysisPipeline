"""Tests for dashboard.html generation."""
from __future__ import annotations

import pytest
from pathlib import Path


def _run_pipeline_to_result():
    import os
    os.environ.setdefault("FIXED_NOW", "2026-06-05T10:00:00Z")
    csv = str(Path(__file__).parent.parent / "data" / "sample_account" / "sample_margin_account.csv")
    from src.main import run_pipeline
    return run_pipeline(csv)


def test_dashboard_generated():
    result = _run_pipeline_to_result()
    assert result.dashboard_path is not None
    dp = Path(result.dashboard_path)
    assert dp.exists()
    assert dp.suffix == ".html"


def test_dashboard_contains_key_sections():
    result = _run_pipeline_to_result()
    html = Path(result.dashboard_path).read_text(encoding="utf-8")
    # Warning banner
    assert "Live trading disabled" in html
    assert "Not financial advice" in html
    # Run metadata section
    assert result.run_id in html
    assert "Run Metadata" in html
    # Account summary section
    assert "Account Summary" in html
    # Candidates section
    assert "Candidate" in html


def test_dashboard_no_cdn_dependencies():
    """Dashboard must work offline — no external CDN links."""
    result = _run_pipeline_to_result()
    html = Path(result.dashboard_path).read_text(encoding="utf-8")
    # No external CDN
    assert "cdn.jsdelivr.net" not in html
    assert "cdnjs.cloudflare.com" not in html
    assert "bootstrapcdn" not in html


def test_dashboard_replay_badge():
    """Replay mode should show REPLAY MODE badge."""
    result = _run_pipeline_to_result()
    # Run a replay
    result_json = Path(result.report_markdown_path).parent / "daily_run_result.json"
    from src.main import run_replay
    replay = run_replay(str(result_json))
    assert replay.dashboard_path is not None
    replay_html = Path(replay.dashboard_path).read_text(encoding="utf-8")
    assert "REPLAY MODE" in replay_html


def test_dashboard_generate_standalone(tmp_path):
    """Test generate_dashboard directly."""
    result = _run_pipeline_to_result()
    from src.dashboard_layer.static_dashboard import generate_dashboard
    path = generate_dashboard(result, tmp_path)
    assert path.exists()
    html = path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html
