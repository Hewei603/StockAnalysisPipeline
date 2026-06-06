"""Approval token data models for Cyborg-Quant-Pipeline."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OrderIntent(BaseModel):
    run_id: str
    ticker: str
    action: str
    notional: float
    risk_plan_hash: str
    created_at: datetime
    expires_at: datetime


class ApprovalToken(BaseModel):
    token_id: str
    order_intent_hash: str
    expires_at: datetime
    used_at: Optional[datetime] = None
    status: str = "PENDING"  # PENDING/APPROVED/REJECTED/EXPIRED/USED
    signature: str = ""
