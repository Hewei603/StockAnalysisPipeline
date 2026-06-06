"""CLI entry point for Cyborg-Quant-Pipeline.

Usage:
    python -m src.cli daily --account-csv data/sample_account/sample_margin_account.csv
    python -m src.cli replay --from data/outputs/.../daily_run_result.json
    python -m src.cli validate-config
    python -m src.cli inspect-run data/outputs/.../daily_run_result.json
    python -m src.cli demo
    python -m src.cli smoke-sec
    python -m src.cli smoke-yfinance
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _get_sample_csv() -> str:
    root = Path(__file__).parent.parent.parent
    return str(root / "data" / "sample_account" / "sample_margin_account.csv")


def _print_result(result, replay: bool = False) -> None:
    mode_label = "Replay Complete" if replay else "Daily Run Complete"
    print("\n" + "=" * 60)
    print(f"Cyborg-Quant-Pipeline — {mode_label}")
    print("=" * 60)
    print(f"Run ID          : {result.run_id}")
    if replay and result.run_metadata and result.run_metadata.replayed_from_run_id:
        print(f"Replayed From   : {result.run_metadata.replayed_from_run_id}")
    print(f"Data Mode       : {result.data_mode.value}")
    print(f"Tickers analyzed: {len(result.research_packets)}")
    print(f"Report          : {result.report_markdown_path}")
    if result.dashboard_path:
        print(f"Dashboard       : {result.dashboard_path}")
    if result.metrics_path:
        print(f"Metrics         : {result.metrics_path}")
    if result.health_path:
        print(f"Health          : {result.health_path}")
    if result.decision_journal_path:
        print(f"Decision Journal: {result.decision_journal_path}")
    result_json = Path(result.report_markdown_path).parent / "daily_run_result.json"
    print(f"Run Result JSON : {result_json}")
    if result.evidence_manifest_path:
        print(f"Evidence Manifest: {result.evidence_manifest_path}")
    if result.cache_manifest_path:
        print(f"Cache Manifest  : {result.cache_manifest_path}")
    print("=" * 60)
    print()
    if replay:
        print("NOTE: REPLAY MODE — no data providers were called.")
    else:
        print("NOTE: Live trading is DISABLED. This is a report-only pipeline.")
    print("      All plans have executable=false.")
    print()


def cmd_daily(args: argparse.Namespace) -> int:
    csv_path = Path(args.account_csv)
    if not csv_path.exists():
        print(f"ERROR: Account CSV not found: {csv_path}", file=sys.stderr)
        return 1
    from src.main import run_pipeline
    try:
        result = run_pipeline(str(csv_path))
    except Exception as exc:
        print(f"ERROR: Pipeline failed: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1
    _print_result(result, replay=False)
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    replay_path = Path(args.replay_from)
    if not replay_path.exists():
        print(f"ERROR: Replay source not found: {replay_path}", file=sys.stderr)
        return 1
    from src.main import run_replay
    try:
        result = run_replay(str(replay_path))
    except Exception as exc:
        print(f"ERROR: Replay failed: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1
    _print_result(result, replay=True)
    return 0


def cmd_validate_config(args: argparse.Namespace) -> int:
    from src.config import config, validate_config, sanitized_config_summary
    errors = validate_config(config)
    summary = sanitized_config_summary(config)
    print("\nCyborg-Quant-Pipeline — Config Validation")
    print("=" * 50)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("=" * 50)
    if errors:
        print(f"\nWARNINGS ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
        return 1
    else:
        print("\nConfig is valid (no dangerous flag combinations).")
        return 0


def cmd_inspect_run(args: argparse.Namespace) -> int:
    run_path = Path(args.run_path)
    if not run_path.exists():
        print(f"ERROR: Path not found: {run_path}", file=sys.stderr)
        return 1
    # Accept both directory and direct JSON file
    if run_path.is_dir():
        json_file = run_path / "daily_run_result.json"
    else:
        json_file = run_path
    if not json_file.exists():
        print(f"ERROR: daily_run_result.json not found at: {json_file}", file=sys.stderr)
        return 1
    from src.schemas import DailyRunResult
    data = json.loads(json_file.read_text(encoding="utf-8"))
    result = DailyRunResult.model_validate(data)
    print("\nCyborg-Quant-Pipeline — Run Inspection")
    print("=" * 60)
    print(f"Run ID           : {result.run_id}")
    print(f"Schema Version   : {result.schema_version}")
    print(f"Generated At     : {result.generated_at}")
    print(f"Data Mode        : {result.data_mode.value}")
    print(f"Candidates       : {len(result.candidates)}")
    print(f"Research Packets : {len(result.research_packets)}")
    print(f"Debate Signals   : {len(result.debate_signals)}")
    print(f"Risk Plans       : {len(result.risk_plans)}")
    if result.run_metadata:
        rm = result.run_metadata
        print(f"Replay Mode      : {rm.replay_mode}")
        print(f"App Env          : {rm.app_env}")
        print(f"Providers        : {', '.join(rm.provider_names)}")
    print(f"Report           : {result.report_markdown_path}")
    if result.dashboard_path:
        print(f"Dashboard        : {result.dashboard_path}")
    if result.metrics_path:
        print(f"Metrics          : {result.metrics_path}")
    if result.decision_journal_path:
        print(f"Decision Journal : {result.decision_journal_path}")
    print("=" * 60)
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    csv_path = _get_sample_csv()
    if not Path(csv_path).exists():
        print(f"ERROR: Sample CSV not found: {csv_path}", file=sys.stderr)
        return 1
    from src.main import run_pipeline
    print("\nRunning demo with sample account CSV...")
    try:
        result = run_pipeline(csv_path)
    except Exception as exc:
        print(f"ERROR: Demo failed: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1
    _print_result(result, replay=False)
    return 0


def cmd_smoke_sec(args: argparse.Namespace) -> int:
    root = Path(__file__).parent.parent.parent
    script = root / "scripts" / "smoke_sec_provider.py"
    if not script.exists():
        print(f"ERROR: Script not found: {script}", file=sys.stderr)
        return 1
    import subprocess
    ret = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(root),
    )
    return ret.returncode


def cmd_smoke_yfinance(args: argparse.Namespace) -> int:
    root = Path(__file__).parent.parent.parent
    script = root / "scripts" / "smoke_yfinance_provider.py"
    if not script.exists():
        print(f"ERROR: Script not found: {script}", file=sys.stderr)
        return 1
    import subprocess
    ret = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(root),
    )
    return ret.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cyborg-quant",
        description="Cyborg-Quant-Pipeline CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # daily
    p_daily = subparsers.add_parser("daily", help="Run daily pipeline")
    p_daily.add_argument("--account-csv", required=True, help="Path to margin account CSV")

    # replay
    p_replay = subparsers.add_parser("replay", help="Replay from saved run result")
    p_replay.add_argument(
        "--from", dest="replay_from", required=True,
        help="Path to daily_run_result.json",
    )

    # validate-config
    subparsers.add_parser("validate-config", help="Validate config and print summary")

    # inspect-run
    p_inspect = subparsers.add_parser("inspect-run", help="Inspect a saved run")
    p_inspect.add_argument("run_path", help="Path to run directory or daily_run_result.json")

    # demo
    subparsers.add_parser("demo", help="Run demo with sample account CSV")

    # smoke-sec
    subparsers.add_parser("smoke-sec", help="Run SEC provider smoke test")

    # smoke-yfinance
    subparsers.add_parser("smoke-yfinance", help="Run yfinance provider smoke test")

    parsed = parser.parse_args(argv)

    dispatch = {
        "daily": cmd_daily,
        "replay": cmd_replay,
        "validate-config": cmd_validate_config,
        "inspect-run": cmd_inspect_run,
        "demo": cmd_demo,
        "smoke-sec": cmd_smoke_sec,
        "smoke-yfinance": cmd_smoke_yfinance,
    }
    fn = dispatch.get(parsed.command)
    if fn is None:
        parser.print_help()
        return 1
    return fn(parsed)


if __name__ == "__main__":
    sys.exit(main())
