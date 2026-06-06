"""Tests for HMAC-signed approval tokens."""
from __future__ import annotations

import pytest
import time
from datetime import datetime, timezone, timedelta
from src.approval_layer.approval_token import OrderIntent, ApprovalToken
from src.approval_layer.approval_store import ApprovalStore
from src.approval_layer.approval_service import ApprovalService
from src.core.errors import ApprovalError


def _make_intent(**kwargs) -> OrderIntent:
    now = datetime.now(timezone.utc)
    defaults = {
        "run_id": "run-test-001",
        "ticker": "TSLA",
        "action": "BUY",
        "notional": 1000.0,
        "risk_plan_hash": "abc123",
        "created_at": now,
        "expires_at": now + timedelta(hours=1),
    }
    defaults.update(kwargs)
    return OrderIntent(**defaults)


def test_create_token_returns_approval_token():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    assert isinstance(token, ApprovalToken)
    assert token.status == "PENDING"
    assert token.signature != ""


def test_verify_token_valid():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    verified = service.verify_token(token.token_id, intent)
    assert verified.token_id == token.token_id


def test_use_token_marks_used():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    used = service.use_token(token.token_id, intent)
    assert used.status == "USED"
    assert used.used_at is not None


def test_used_token_cannot_be_reused():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    service.use_token(token.token_id, intent)
    with pytest.raises(ApprovalError, match="USED"):
        service.use_token(token.token_id, intent)


def test_expired_token_raises():
    service = ApprovalService(ttl_seconds=1)
    intent = _make_intent()
    token = service.create_token(intent)
    # Manually expire the token
    store = service._store
    expired = token.model_copy(update={"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)})
    store.save(expired)
    with pytest.raises(ApprovalError, match="expired"):
        service.verify_token(token.token_id, intent)


def test_tampered_intent_raises():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    tampered = _make_intent(notional=999999.0)
    with pytest.raises(ApprovalError, match="hash mismatch"):
        service.verify_token(token.token_id, tampered)


def test_nonexistent_token_raises():
    service = ApprovalService()
    intent = _make_intent()
    with pytest.raises(ApprovalError, match="not found"):
        service.verify_token("nonexistent-token-id", intent)


def test_signature_invalid_raises():
    service = ApprovalService()
    intent = _make_intent()
    token = service.create_token(intent)
    # Tamper with the signature
    bad_token = token.model_copy(update={"signature": "bad_signature_xyz"})
    service._store.save(bad_token)
    with pytest.raises(ApprovalError, match="Signature invalid"):
        service.verify_token(token.token_id, intent)
