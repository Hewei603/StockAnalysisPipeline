"""Run summary table printer for Cyborg-Quant-Pipeline."""
from __future__ import annotations

from src.schemas import DailyRunResult


def print_run_summary(result: DailyRunResult) -> None:
    """Print a clean summary table to console after each run."""
    print()
    print("=" * 72)
    print(f"  Run Summary: {result.run_id}")
    print(f"  Data Mode  : {result.data_mode.value}")
    print(f"  Generated  : {result.generated_at}")
    print("=" * 72)
    print(f"  {'Ticker':<8} {'AI Action':<12} {'Risk Action':<12} {'Notional':>10} {'Blocks'}")
    print("-" * 72)

    plan_map = {p.ticker: p for p in result.risk_plans}
    signal_map = {s.ticker: s for s in result.debate_signals}

    for packet in result.research_packets:
        ticker = packet.ticker
        plan = plan_map.get(ticker)
        signal = signal_map.get(ticker)
        ai_action = signal.action.value if signal else "?"
        risk_action = plan.final_action.value if plan else "?"
        notional = f"${plan.risk_adjusted_notional:.0f}" if plan else "?"
        blocks = "|".join(plan.hard_blocks[:2]) if plan and plan.hard_blocks else "-"
        if len(blocks) > 28:
            blocks = blocks[:25] + "..."
        print(f"  {ticker:<8} {ai_action:<12} {risk_action:<12} {notional:>10} {blocks}")

    print("=" * 72)
    print(f"  Tickers: {len(result.research_packets)} | Plans blocked: {sum(1 for p in result.risk_plans if p.hard_blocks)}")
    print("  NOTE: All plans have executable=false. Live trading is disabled.")
    print()
