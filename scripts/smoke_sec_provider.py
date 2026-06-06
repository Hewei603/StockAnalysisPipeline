"""Smoke test script for SEC EDGAR provider.

This script makes REAL network calls to SEC EDGAR.
Do NOT run this in pytest — it's a manual smoke test only.
This script does NOT place any trades — it is research/read-only.

Usage:
    python scripts/smoke_sec_provider.py --tickers AAPL,MSFT --user-agent "YourName your@example.com"
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="SEC EDGAR provider smoke test")
    parser.add_argument("--tickers", required=True, help="Comma-separated tickers, e.g. AAPL,MSFT")
    parser.add_argument(
        "--user-agent",
        default="Cyborg-Quant-Pipeline smoke-test@example.com",
        help="SEC-required User-Agent string (your name + email)",
    )
    args = parser.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]
    if not tickers:
        print("ERROR: No tickers provided.", file=sys.stderr)
        return 1

    # Override config user agent for this run
    import os
    os.environ["SEC_USER_AGENT"] = args.user_agent
    os.environ["REAL_DATA_ENABLED"] = "true"
    os.environ["SEC_PROVIDER_ENABLED"] = "true"

    # Add project root to path
    root = Path(__file__).parent.parent
    sys.path.insert(0, str(root))

    from src.data_layer.sec_provider import SecEdgarProvider

    provider = SecEdgarProvider()
    results: dict = {"tickers": {}, "health": None}

    print(f"SEC EDGAR smoke test — {len(tickers)} tickers")
    print(f"User-Agent: {args.user_agent}")
    print("-" * 60)

    for ticker in tickers:
        print(f"Fetching filings for {ticker}...")
        events = provider.get_filing_events(ticker)
        results["tickers"][ticker] = {
            "event_count": len(events),
            "events": [
                {
                    "form_type": e.form_type,
                    "filed_at": e.filed_at.isoformat(),
                    "summary": e.summary[:100],
                    "data_mode": e.data_mode.value,
                }
                for e in events[:5]  # first 5 only
            ],
        }
        print(f"  -> {len(events)} filing events (data_mode={events[0].data_mode.value if events else 'none'})")

    health = provider.health_report(tickers)
    results["health"] = {
        "provider_name": health.provider_name,
        "status": health.status,
        "data_mode": health.data_mode.value,
        "tickers_served": health.tickers_served,
        "error_message": health.error_message,
    }

    print("-" * 60)
    print(f"Provider status: {health.status}")
    if health.error_message:
        print(f"Error: {health.error_message}")

    # Write output
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_dir = root / "data" / "outputs" / "smoke"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"sec_{ts}.json"
    output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Output: {output_path}")

    return 0 if health.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
