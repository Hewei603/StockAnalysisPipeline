"""OpenClaw adapter placeholder.

OpenClaw (external/openclaw-main) is a TypeScript/Node.js multi-channel AI gateway.
It supports 150+ notification channels (Slack, Discord, Telegram, WeChat, Feishu, etc.)
via an extensible gateway pattern.

MVP does NOT import OpenClaw directly because:
1. OpenClaw is TypeScript; Python would require subprocess/REST bridge.
2. The external directory is READ-ONLY reference.
3. MVP is network-free; OpenClaw requires channel API tokens.

Future integration strategy:
- Run OpenClaw as a sidecar service (docker-compose).
- POST the card_payload.json to OpenClaw's REST inbound endpoint.
- OpenClaw routes to configured channels (Feishu, Slack, WeChat, etc.).
- Use the gateway pattern from external/openclaw-main/extensions/ as reference.

This module provides a safe stub that saves payload to disk.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def render_or_save_payload(payload: dict[str, Any], path: Path) -> None:
    """Save notification payload to disk (future: POST to OpenClaw REST endpoint).

    In MVP, this is a no-op network-wise. The payload is already written by
    card_builder; this method exists as the integration point for future use.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("OpenClaw adapter: payload saved to %s (no network call in MVP)", path)
