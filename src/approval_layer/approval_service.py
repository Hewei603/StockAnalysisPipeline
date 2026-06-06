"""Approval service for creating, verifying, and using approval tokens."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from src.approval_layer.approval_store import ApprovalStore
from src.approval_layer.approval_token import ApprovalToken, OrderIntent
from src.core.errors import ApprovalError
from src.core.hashing import hash_dict

logger = logging.getLogger(__name__)

_ephemeral_secret: Optional[str] = None


def _get_approval_secret() -> str:
    global _ephemeral_secret
    try:
        from src.config import config
        secret = config.APPROVAL_SECRET
    except Exception:
        secret = os.environ.get("APPROVAL_SECRET", "")

    if secret:
        return secret

    if _ephemeral_secret is None:
        _ephemeral_secret = secrets.token_hex(32)
        logger.warning(
            "APPROVAL_SECRET not set — using ephemeral dev secret. "
            "DO NOT use in production. Set APPROVAL_SECRET env var."
        )
    return _ephemeral_secret


def _sign(token_id: str, intent_hash: str, secret: str) -> str:
    msg = f"{token_id}:{intent_hash}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _intent_hash(intent: OrderIntent) -> str:
    return hash_dict({
        "run_id": intent.run_id,
        "ticker": intent.ticker,
        "action": intent.action,
        "notional": intent.notional,
        "risk_plan_hash": intent.risk_plan_hash,
    })


class ApprovalService:
    def __init__(self, store: Optional[ApprovalStore] = None, ttl_seconds: int = 3600) -> None:
        self._store = store or ApprovalStore()
        self._ttl_seconds = ttl_seconds

    def create_token(self, intent: OrderIntent) -> ApprovalToken:
        """Create and sign an approval token for the given order intent."""
        token_id = str(uuid.uuid4())
        intent_hash = _intent_hash(intent)
        secret = _get_approval_secret()
        signature = _sign(token_id, intent_hash, secret)
        now = datetime.now(timezone.utc)
        token = ApprovalToken(
            token_id=token_id,
            order_intent_hash=intent_hash,
            expires_at=now + timedelta(seconds=self._ttl_seconds),
            status="PENDING",
            signature=signature,
        )
        self._store.save(token)
        return token

    def verify_token(self, token_id: str, intent: OrderIntent) -> ApprovalToken:
        """Verify token. Raises ApprovalError if invalid/expired/used/tampered."""
        token = self._store.get(token_id)
        if token is None:
            raise ApprovalError(f"Token not found: {token_id}")

        now = datetime.now(timezone.utc)
        if now > token.expires_at:
            token = token.model_copy(update={"status": "EXPIRED"})
            self._store.save(token)
            raise ApprovalError(f"Token expired: {token_id}")

        if token.status in ("USED", "REJECTED", "EXPIRED"):
            raise ApprovalError(f"Token already {token.status}: {token_id}")

        intent_hash = _intent_hash(intent)
        if intent_hash != token.order_intent_hash:
            raise ApprovalError(f"Intent hash mismatch for token: {token_id}")

        secret = _get_approval_secret()
        expected_sig = _sign(token_id, intent_hash, secret)
        if not hmac.compare_digest(expected_sig, token.signature):
            raise ApprovalError(f"Signature invalid for token: {token_id}")

        return token

    def use_token(self, token_id: str, intent: OrderIntent) -> ApprovalToken:
        """Verify and mark token as used. Raises ApprovalError on failure."""
        token = self.verify_token(token_id, intent)
        used_token = token.model_copy(update={
            "status": "USED",
            "used_at": datetime.now(timezone.utc),
        })
        self._store.save(used_token)
        return used_token
