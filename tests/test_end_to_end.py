"""End-to-end test: runs the full pipeline and verifies all outputs."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run_pipeline():
    """Run the pipeline directly via Python import (faster than subprocess)."""
    from src.main import run_pipeline
    return run_pipeline("data/sample_account/sample_margin_account.csv")


def test_pipeline_succeeds():
    result = _run_pipeline()
    assert result is not None
    assert result.run_id is not None


def test_report_file_exists():
    result = _run_pipeline()
    assert Path(result.report_markdown_path).exists()


def test_card_payload_exists():
    result = _run_pipeline()
    assert Path(result.card_payload_path).exists()


def test_daily_run_result_json_exists():
    result = _run_pipeline()
    result_json = Path(result.report_markdown_path).parent / "daily_run_result.json"
    assert result_json.exists()


def test_live_trading_disabled_in_result():
    result = _run_pipeline()
    card_path = Path(result.card_payload_path)
    payload = json.loads(card_path.read_text(encoding="utf-8"))
    assert payload["live_trading_enabled"] is False


def test_confirm_execute_disabled_in_payload():
    result = _run_pipeline()
    card_path = Path(result.card_payload_path)
    payload = json.loads(card_path.read_text(encoding="utf-8"))
    for card in payload["cards"]:
        for btn in card["buttons"]:
            if btn["action"] == "CONFIRM_EXECUTE":
                assert btn["enabled"] is False


def test_all_plans_executable_false():
    result = _run_pipeline()
    for plan in result.risk_plans:
        assert plan.executable is False, f"{plan.ticker} has executable=True"


def test_mock_data_cannot_lead_to_live_execution():
    result = _run_pipeline()
    assert result.data_mode.value == "MOCK"
    for plan in result.risk_plans:
        assert plan.executable is False
        assert plan.risk_adjusted_notional >= 0  # can be 0 due to mock block


def test_has_research_packets():
    result = _run_pipeline()
    assert len(result.research_packets) > 0


def test_has_debate_signals():
    result = _run_pipeline()
    assert len(result.debate_signals) > 0


def test_run_daily_script_via_subprocess():
    """Test that run_daily.py runs successfully as a script."""
    proc = subprocess.run(
        [sys.executable, "run_daily.py",
         "--account-csv", "data/sample_account/sample_margin_account.csv"],
        capture_output=True, text=True, cwd=str(Path(__file__).parent.parent),
    )
    assert proc.returncode == 0, f"run_daily.py failed:\n{proc.stderr}"
    assert "Run ID" in proc.stdout or "run-" in proc.stdout


def test_research_packets_have_data_quality_score():
    result = _run_pipeline()
    for pkt in result.research_packets:
        assert 0.0 <= pkt.data_quality_score <= 1.0


def test_result_has_external_manifest_path():
    result = _run_pipeline()
    # external_manifest_path may be set or None, but should not raise
    assert result.external_manifest_path is None or isinstance(result.external_manifest_path, str)


def test_card_payload_has_provider_health_summary():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    assert "provider_health_summary" in payload


def test_card_payload_cards_have_data_quality_score():
    result = _run_pipeline()
    payload = json.loads(Path(result.card_payload_path).read_text(encoding="utf-8"))
    for card in payload["cards"]:
        assert "data_quality_score" in card

