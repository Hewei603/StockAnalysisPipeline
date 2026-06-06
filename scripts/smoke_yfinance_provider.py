"""Smoke test script for yfinance price provider.

This script makes REAL network calls via yfinance.
Do NOT run this in pytest — it's a manual smoke test only.
Requires: pip install -r requirements-realdata.txt

Usage:
    python scripts/smoke_yfinance_provider.py --tickers AAPL,MSFT
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="yfinance provider smoke test")
    parser.add_argument("--tickers", required=True, help="Comma-separated tickers, e.g. AAPL,MSFT")
    args = parser.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(",") if t.strip()]
    if not tickers:
        print("ERROR: No tickers provided.", file=sys.stderr)
        return 1

    root = Path(__file__).parent.parent
    sys.path.insert(0, str(root))

    import os
    os.environ["REAL_DATA_ENABLED"] = "true"
    os.environ["YFINANCE_PROVIDER_ENABLED"] = "true"

    try:
        import yfinance  # noqa: F401
    except ImportError:
        print("ERROR: yfinance not installed.", file=sys.stderr)
        print("Run: pip install -r requirements-realdata.txt", file=sys.stderr)
        return 1

    from src.data_layer.yfinance_provider import YFinancePriceProvider

    provider = YFinancePriceProvider()
    results: dict = {"tickers": {}, "health": None}

    print(f"yfinance smoke test — {len(tickers)} tickers (RESEARCH_ONLY)")
    print("-" * 60)

    for ticker in tickers:
        print(f"Fetching price snapshot for {ticker}...")
        snap = provider.get_market_snapshot(ticker)
        results["tickers"][ticker] = {
            "last_price": snap.last_price,
            "prev_close": snap.prev_close,
            "change_pct": snap.change_pct,
            "data_mode": snap.data_mode.value,
            "fetched_at": snap.fetched_at.isoformat(),
        }
        print(f"  -> last_price={snap.last_price:.2f}, mode={snap.data_mode.value}")

    health = provider.health_report(tickers)
    results["health"] = {
        "provider_name": health.provider_name,
        "status": health.status,
        "source_trust": health.source_trust.value,
        "data_mode": health.data_mode.value,
        "tickers_served": health.tickers_served,
        "error_message": health.error_message,
    }

    print("-" * 60)
    print(f"Provider status: {health.status}")
    print(f"Source trust: {health.source_trust.value} (RESEARCH_ONLY — cannot drive trades)")
    if health.error_message:
        print(f"Error: {health.error_message}")

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_dir = root / "data" / "outputs" / "smoke"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"yfinance_{ts}.json"
    output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Output: {output_path}")

    return 0 if health.status == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
