"""Notification registry — returns active notification adapters based on config."""
from __future__ import annotations

from typing import Any


def get_notification_adapters(output_dir=None) -> list:
    """Return active notification adapters. Default: empty list (no notifications)."""
    try:
        from src.config import config
        if not config.NOTIFICATIONS_ENABLED:
            return []

        adapters = []
        from src.notify_layer.generic_webhook_adapter import GenericWebhookAdapter
        from src.notify_layer.feishu_card_adapter import FeishuCardAdapter

        if config.GENERIC_WEBHOOK_URL:
            adapters.append(GenericWebhookAdapter(
                webhook_url=config.GENERIC_WEBHOOK_URL,
                enabled=config.NOTIFICATIONS_ENABLED,
                dry_run=config.NOTIFICATION_DRY_RUN,
                output_dir=output_dir,
            ))

        if config.FEISHU_WEBHOOK_URL:
            adapters.append(FeishuCardAdapter(
                webhook_url=config.FEISHU_WEBHOOK_URL,
                enabled=config.NOTIFICATIONS_ENABLED,
                dry_run=config.NOTIFICATION_DRY_RUN,
                output_dir=output_dir,
            ))

        return adapters
    except Exception:
        return []
