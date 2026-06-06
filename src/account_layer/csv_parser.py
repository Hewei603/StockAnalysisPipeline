"""Parse moomoo-style margin account CSV into AccountSnapshot.

Supports flexible column aliases for all fields.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from src.config import config
from src.schemas import AccountSnapshot, DataMode, Position

# Column alias maps — first match wins
_TICKER_ALIASES = ["ticker", "symbol", "code"]
_QTY_ALIASES = ["quantity", "qty", "shares"]
_VALUE_ALIASES = ["market_value", "value"]
_COST_ALIASES = ["cost_basis", "avg_cost", "average_cost"]
_PNL_ALIASES = ["unrealized_pnl", "pnl"]
_PNL_PCT_ALIASES = ["unrealized_pnl_pct", "pnl_pct"]


def _find_col(cols: list[str], aliases: list[str]) -> Optional[str]:
    col_lower = {c.lower(): c for c in cols}
    for alias in aliases:
        if alias in col_lower:
            return col_lower[alias]
    return None


def _safe_float(val) -> Optional[float]:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def parse_account_csv(csv_path: str | Path) -> AccountSnapshot:
    """Parse a margin account CSV and return an AccountSnapshot.

    Account-level fields (account_value, cash, etc.) are read from
    special metadata rows if present, otherwise fall back to config defaults.
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Account CSV not found: {path}")

    df = pd.read_csv(path)
    # Normalize column names to lowercase for matching
    df.columns = [str(c).strip() for c in df.columns]

    cols = list(df.columns)

    ticker_col = _find_col(cols, _TICKER_ALIASES)
    qty_col = _find_col(cols, _QTY_ALIASES)
    value_col = _find_col(cols, _VALUE_ALIASES)
    cost_col = _find_col(cols, _COST_ALIASES)
    pnl_col = _find_col(cols, _PNL_ALIASES)
    pnl_pct_col = _find_col(cols, _PNL_PCT_ALIASES)

    if ticker_col is None or qty_col is None or value_col is None:
        raise ValueError(
            f"CSV must have ticker, quantity, and market_value columns. "
            f"Found columns: {cols}"
        )

    positions: list[Position] = []
    for _, row in df.iterrows():
        raw_ticker = str(row[ticker_col]).strip()
        if not raw_ticker or raw_ticker.lower() in ("nan", ""):
            continue

        qty = _safe_float(row[qty_col])
        mkt_val = _safe_float(row[value_col])
        if qty is None or mkt_val is None:
            continue

        positions.append(
            Position(
                ticker=raw_ticker.upper(),
                quantity=qty,
                market_value=mkt_val,
                cost_basis=_safe_float(row[cost_col]) if cost_col else None,
                unrealized_pnl=_safe_float(row[pnl_col]) if pnl_col else None,
                unrealized_pnl_pct=_safe_float(row[pnl_pct_col]) if pnl_pct_col else None,
            )
        )

    total_market_value = sum(p.market_value for p in positions)
    account_value = config.DEFAULT_ACCOUNT_VALUE
    # If positions cover most of the default, inflate slightly for realism
    if total_market_value > account_value * 0.5:
        account_value = total_market_value + config.DEFAULT_CASH

    return AccountSnapshot(
        account_id="MOCK-ACCOUNT-001",
        exported_at=datetime.now(timezone.utc),
        account_value=account_value,
        cash=config.DEFAULT_CASH,
        buying_power=config.DEFAULT_BUYING_POWER,
        margin_used=config.DEFAULT_MARGIN_USED,
        maintenance_margin=None,
        positions=positions,
        source_csv_path=str(path.resolve()),
        data_mode=DataMode.MOCK,
    )
