"""Local paper broker adapter.

Simulates order receipts and writes to data/paper_trading/ledger.jsonl.
Requires PAPER_TRADING_ENABLED=true.
Never calls external APIs.
All receipts are marked SIMULATED.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from src.execute_layer.broker_adapter import BrokerAdapter
from src.schemas import RiskAdjustedTradePlan

logger = logging.getLogger(__name__)


class LocalPaperBrokerAdapter(BrokerAdapter):
    """Paper broker that writes simulated order receipts to ledger.jsonl."""

    def __init__(
        self,
        ledger_dir: Optional[Path] = None,
        require_approval: bool = True,
    ) -> None:
        self._require_approval = require_approval
        if ledger_dir is None:
            from src.core.paths import paper_trading_dir
            ledger_dir = paper_trading_dir()
        self._ledger_path = ledger_dir / "ledger.jsonl"

    @property
    def adapter_name(self) -> str:
        return "LocalPaperBroker"

    @property
    def supports_live_trading(self) -> bool:
        return False

    def submit_plan(self, plan: RiskAdjustedTradePlan, approval_token_id: Optional[str] = None, **kwargs: Any) -> dict:
        """Submit a plan to the paper ledger. Checks PAPER_TRADING_ENABLED."""
        try:
            from src.config import config
            if not config.PAPER_TRADING_ENABLED:
                return {
                    "status": "REJECTED",
                    "reason": "PAPER_TRADING_ENABLED=false",
                    "ticker": plan.ticker,
                    "simulated": True,
                }
        except Exception:
            return {"status": "REJECTED", "reason": "Config unavailable", "ticker": plan.ticker, "simulated": True}

        if plan.executable:
            # In MVP, executable is always false — this branch is unreachable
            status = "SIMULATED_FILLED"
        else:
            status = "SIMULATED_SKIPPED_NOT_EXECUTABLE"

        if self._require_approval and not approval_token_id:
            return {
                "status": "REJECTED",
                "reason": "APPROVAL_REQUIRED: no approval_token_id provided",
                "ticker": plan.ticker,
                "simulated": True,
            }

        receipt = {
            "receipt_id": str(uuid.uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "ticker": plan.ticker,
            "action": plan.final_action.value,
            "notional": plan.risk_adjusted_notional,
            "status": status,
            "simulated": True,
            "approval_token_id": approval_token_id,
            "note": "Paper simulation only. No real orders placed.",
        }

        self._write_ledger(receipt)
        logger.info("PaperBroker: %s %s → %s [SIMULATED]", plan.final_action.value, plan.ticker, status)
        return receipt

    def _write_ledger(self, receipt: dict) -> None:
        self._ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(receipt, ensure_ascii=False) + "\n")

    def health_check(self) -> dict:
        return {
            "adapter": self.adapter_name,
            "supports_live_trading": False,
            "ledger_path": str(self._ledger_path),
            "status": "ok",
        }
