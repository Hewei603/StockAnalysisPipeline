"""Tests for notification adapters (dry-run behavior, no network calls)."""
from __future__ import annotations

import json
import pytest
from pathlib import Path
from unittest.mock import patch


def test_generic_webhook_disabled_does_nothing():
    from src.notify_layer.generic_webhook_adapter import GenericWebhookAdapter
    adapter = GenericWebhookAdapter(enabled=False)
    result = adapter.send({"test": "payload"})
    assert result["status"] == "disabled"


def test_generic_webhook_dry_run_writes_file(tmp_path):
    from src.notify_layer.generic_webhook_adapter import GenericWebhookAdapter
    adapter = GenericWebhookAdapter(
        webhook_url="https://example.com/hook",
        enabled=True,
        dry_run=True,
        output_dir=tmp_path,
    )
    result = adapter.send({"title": "Test Report", "run_id": "test-123"})
    assert result["status"] == "dry_run"
    written_path = Path(result["path"])
    assert written_path.exists()
    data = json.loads(written_path.read_text(encoding="utf-8"))
    assert data["title"] == "Test Report"


def test_generic_webhook_dry_run_no_network_calls(tmp_path):
    from src.notify_layer.generic_webhook_adapter import GenericWebhookAdapter
    with patch("urllib.request.urlopen") as mock_urlopen:
        adapter = GenericWebhookAdapter(
            webhook_url="https://example.com/hook",
            enabled=True,
            dry_run=True,
            output_dir=tmp_path,
        )
        adapter.send({"test": "data"})
        mock_urlopen.assert_not_called()


def test_generic_webhook_live_failure_does_not_crash(tmp_path):
    from src.notify_layer.generic_webhook_adapter import GenericWebhookAdapter
    with patch("urllib.request.urlopen", side_effect=Exception("Connection refused")):
        adapter = GenericWebhookAdapter(
            webhook_url="https://example.com/hook",
            enabled=True,
            dry_run=False,
        )
        result = adapter.send({"test": "data"})
        # Should not raise, just return error status
        assert result["status"] == "error"


def test_feishu_card_disabled_does_nothing():
    from src.notify_layer.feishu_card_adapter import FeishuCardAdapter
    adapter = FeishuCardAdapter(enabled=False)
    result = adapter.send({"title": "Test"})
    assert result["status"] == "disabled"


def test_feishu_card_dry_run_writes_file(tmp_path):
    from src.notify_layer.feishu_card_adapter import FeishuCardAdapter
    adapter = FeishuCardAdapter(
        webhook_url="https://open.feishu.cn/hook",
        enabled=True,
        dry_run=True,
        output_dir=tmp_path,
    )
    card_payload = {
        "title": "Test Report",
        "run_id": "run-test",
        "data_mode": "MOCK",
        "generated_at": "2026-01-01T00:00:00Z",
        "risk_plans": [{"ticker": "TSLA", "final_action": "NO_TRADE", "hard_blocks": ["MOCK_DATA"]}],
    }
    result = adapter.send(card_payload)
    assert result["status"] == "dry_run"
    written_path = Path(result["path"])
    assert written_path.exists()
    data = json.loads(written_path.read_text(encoding="utf-8"))
    assert "msg_type" in data
    assert data["msg_type"] == "interactive"


def test_notification_registry_default_empty():
    from src.notify_layer.notification_registry import get_notification_adapters
    adapters = get_notification_adapters()
    assert adapters == []
