#!/usr/bin/env python
"""Entry point for the Cyborg-Quant-Pipeline daily run.

Usage (normal):
    python run_daily.py --account-csv data/sample_account/sample_margin_account.csv

Usage (replay):
    python run_daily.py --replay-from data/outputs/YYYY-MM-DD/<run_id>/daily_run_result.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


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
    if getattr(result, "dashboard_path", None):
        print(f"Dashboard       : {result.dashboard_path}")
    if getattr(result, "metrics_path", None):
        print(f"Metrics         : {result.metrics_path}")
    if getattr(result, "health_path", None):
        print(f"Health          : {result.health_path}")
    if getattr(result, "decision_journal_path", None):
        print(f"Decision Journal: {result.decision_journal_path}")
    print(f"Card Payload    : {result.card_payload_path}")
    result_json = Path(result.report_markdown_path).parent / "daily_run_result.json"
    print(f"Run Result JSON : {result_json}")
    if result.evidence_manifest_path:
        print(f"Evidence Manifest: {result.evidence_manifest_path}")
    if result.cache_manifest_path:
        print(f"Cache Manifest  : {result.cache_manifest_path}")
    if result.external_manifest_path:
        print(f"External Manifest: {result.external_manifest_path}")
    log_dir = Path(__file__).parent / "data" / "logs"
    print(f"Log             : {log_dir / result.run_id}.log")
    print("=" * 60)
    print()
    if replay:
        print("NOTE: REPLAY MODE — no data providers were called.")
        print("      Report/card regenerated from saved DailyRunResult.")
    else:
        print("NOTE: Live trading is DISABLED. This is a report-only MVP.")
    print("      All plans have executable=false.")
    print("      MOCK data cannot trigger real orders.")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Cyborg-Quant-Pipeline daily runner")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--account-csv", help="Path to margin account CSV")
    group.add_argument(
        "--replay-from",
        help="Path to daily_run_result.json to replay (no network calls)",
    )
    args = parser.parse_args()

    if args.replay_from:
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

    # Normal run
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


if __name__ == "__main__":
    sys.exit(main())
