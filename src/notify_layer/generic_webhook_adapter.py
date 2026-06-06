"""Generic webhook notification adapter.

NOTIFICATIONS_ENABLED=false, NOTIFICATION_DRY_RUN=true by default.
dry-run: writes payload to disk, logs sanitized summary (redacts webhook URL).
live: POSTs to GENERIC_WEBHOOK_URL only if enabled AND not dry-run.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib import request, error as url_error

logger = logging.getLogger(__name__)


class GenericWebhookAdapter:
    """Sends notification payloads to a generic webhook URL."""

    def __init__(
        self,
        webhook_url: str = "",
        enabled: bool = False,
        dry_run: bool = True,
        output_dir: Optional[Path] = None,
    ) -> None:
        self._webhook_url = webhook_url
        self._enabled = enabled
        self._dry_run = dry_run
        self._output_dir = output_dir

    def send(self, payload: dict, filename: str = "notification_payload.json") -> dict:
        """Send or dry-run a notification payload."""
        if not self._enabled:
            logger.info("GenericWebhookAdapter: notifications disabled, skipping.")
            return {"status": "disabled", "dry_run": self._dry_run}

        payload_str = json.dumps(payload, indent=2, ensure_ascii=False)

        if self._dry_run:
            written_path = self._write_payload(payload_str, filename)
            logger.info(
                "GenericWebhookAdapter: DRY-RUN — payload written to %s (webhook URL redacted)",
                written_path,
            )
            return {"status": "dry_run", "path": str(written_path)}

        # Live send
        if not self._webhook_url:
            logger.warning("GenericWebhookAdapter: no webhook URL configured, skipping send.")
            return {"status": "no_url"}

        try:
            data = payload_str.encode("utf-8")
            req = request.Request(
                self._webhook_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req, timeout=10) as resp:
                status_code = resp.status
            logger.info("GenericWebhookAdapter: sent (HTTP %d) — URL redacted", status_code)
            return {"status": "sent", "http_status": status_code}
        except Exception as exc:
            logger.warning("GenericWebhookAdapter: send failed (%s) — continuing pipeline", exc)
            return {"status": "error", "error": str(exc)}

    def _write_payload(self, payload_str: str, filename: str) -> Path:
        if self._output_dir:
            out_dir = self._output_dir
        else:
            from src.core.paths import outputs_dir
            out_dir = outputs_dir() / "notifications"
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        stem = Path(filename).stem
        path = out_dir / f"{stem}-{ts}.json"
        path.write_text(payload_str, encoding="utf-8")
        return path
