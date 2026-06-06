"""Paper broker: simulates order result when PAPER_TRADING_ENABLED=true.

No external API calls. No live trading. MVP only.
"""
from __future__ import annotations

import logging

from src.config import config
from src.schemas import RiskAdjustedTradePlan

logger = logging.getLogger(__name__)


def simulate_paper_orders(plans: list[RiskAdjustedTradePlan]) -> list[dict]:
    """Return simulated paper order results.

    Only runs if PAPER_TRADING_ENABLED=true. Still never executes real orders.
    """
    if not config.PAPER_TRADING_ENABLED:
        logger.info("Paper trading disabled. Skipping simulation.")
        return []

    results = []
    for plan in plans:
        if plan.executable:
            # In MVP, executable is always false, so this branch is unreachable
            status = "SIMULATED_FILLED"
        else:
            status = "SKIPPED_NOT_EXECUTABLE"

        results.append({
            "ticker": plan.ticker,
            "action": plan.final_action.value,
            "notional": plan.risk_adjusted_notional,
            "status": status,
            "note": "Paper simulation only. No real orders placed.",
        })
        logger.info("Paper broker: %s %s → %s", plan.final_action.value, plan.ticker, status)

    return results
