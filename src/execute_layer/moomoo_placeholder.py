"""Moomoo/Futu broker placeholder.

IMPORTANT: This module does NOT import the futu or moomoo SDK.
IMPORTANT: This module does NOT make any real API calls.
IMPORTANT: Live trading is DISABLED in MVP.

Future integration plan:
1. Install futu-api: pip install futu-api
2. Connect to OpenD gateway (local daemon, not direct broker connection).
3. Enable simulated trading first (SIM_ENV) before paper or live.
4. Require explicit config flag: LIVE_TRADING_ENABLED=true.
5. Require human approval before any executable order.
6. Wrap all order calls with risk engine re-validation.
7. Log all order attempts to audit layer.

Reference:
- Futu OpenD: https://openapi.futunn.com/futu-api-doc/
- Futu Python SDK: pip install futu-api
- moomoo OpenD: same SDK, different account type

This file is a safe stub. No imports, no network, no credentials.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def submit_order_placeholder(ticker: str, action: str, notional: float) -> dict:
    """Placeholder that logs and returns a disabled status.

    Replace with real futu-api calls only after:
    - LIVE_TRADING_ENABLED=true in config
    - Human approval obtained
    - Risk engine re-validation passed
    """
    logger.warning(
        "moomoo_placeholder: order submission called for %s %s $%.0f — "
        "BLOCKED: live trading is disabled in MVP.",
        action, ticker, notional,
    )
    return {
        "ticker": ticker,
        "action": action,
        "notional": notional,
        "status": "BLOCKED_MVP_LIVE_TRADING_DISABLED",
        "executable": False,
        "note": (
            "Live trading is disabled. "
            "Enable LIVE_TRADING_ENABLED=true and obtain human approval before enabling."
        ),
    }
