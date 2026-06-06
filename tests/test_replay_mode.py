"""Tests for replay mode."""
from __future__ import annotations

import json
from pathlib import Path

import pytest


def _run_normal_pipeline() -> "DailyRunResult":
    from src.main import run_pipeline
    return run_pipeline("data/sample_account/sample_margin_account.csv")


def _get_result_json_path(result) -> Path:
    return Path(result.report_markdown_path).parent / "daily_run_result.json"


# ── Basic replay tests ────────────────────────────────────────────────────────

def test_replay_produces_result():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert replayed is not None


def test_replay_run_id_differs_from_original():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert replayed.run_id != original.run_id
    assert replayed.run_id.startswith("replay-")


def test_replay_metadata_marks_replay_mode():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert replayed.run_metadata is not None
    assert replayed.run_metadata.replay_mode is True


def test_replay_metadata_preserves_original_run_id():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert replayed.run_metadata.replayed_from_run_id == original.run_id


def test_replay_report_created():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert Path(replayed.report_markdown_path).exists()


def test_replay_card_created():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert Path(replayed.card_payload_path).exists()


def test_replay_report_marked_as_replay():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    content = Path(replayed.report_markdown_path).read_text(encoding="utf-8")
    assert "回放模式" in content


def test_replay_card_replay_mode_true():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    payload = json.loads(Path(replayed.card_payload_path).read_text(encoding="utf-8"))
    assert payload["replay_mode"] is True


def test_replay_all_plans_executable_false():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    for plan in replayed.risk_plans:
        assert plan.executable is False, f"{plan.ticker} executable is True in replay"


def test_replay_confirm_execute_disabled():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    payload = json.loads(Path(replayed.card_payload_path).read_text(encoding="utf-8"))
    for card in payload["cards"]:
        for btn in card["buttons"]:
            if btn["action"] == "CONFIRM_EXECUTE":
                assert btn["enabled"] is False


def test_replay_live_trading_false():
    from src.main import run_replay
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)
    replayed = run_replay(str(result_json))
    assert replayed.run_metadata.live_trading_enabled is False


def test_replay_missing_file_raises():
    from src.main import run_replay
    with pytest.raises(FileNotFoundError):
        run_replay("data/nonexistent_result.json")


def test_replay_does_not_call_providers():
    """Verify replay mode doesn't call the data provider bundle."""
    from src.main import run_replay
    import src.data_layer.provider_registry as reg

    call_log = []
    original_build = reg.build_provider_bundle

    def tracking_build(*args, **kwargs):
        call_log.append("called")
        return original_build(*args, **kwargs)

    # Run a normal pipeline first
    original = _run_normal_pipeline()
    result_json = _get_result_json_path(original)

    # Patch and replay — provider registry should NOT be called in replay
    reg.build_provider_bundle = tracking_build
    try:
        run_replay(str(result_json))
    finally:
        reg.build_provider_bundle = original_build

    assert len(call_log) == 0, "Replay mode incorrectly called build_provider_bundle"
