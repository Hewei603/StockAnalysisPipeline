"""Feishu card notification adapter.

Formats card_payload into Feishu-compatible card JSON.
Same dry-run/live behavior as GenericWebhookAdapter.
No real credentials required for tests.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib import request

logger = logging.getLogger(__name__)


def _build_feishu_card(card_payload: dict) -> dict:
    """Convert internal card_payload to Feishu interactive card format."""
    title = card_payload.get("title", "Cyborg-Quant-Pipeline Report")
    summary = card_payload.get("summary", "")
    run_id = card_payload.get("run_id", "")
    data_mode = card_payload.get("data_mode", "MOCK")
    generated_at = card_payload.get("generated_at", "")
    risk_plans = card_payload.get("risk_plans", [])

    elements = [
        {
            "tag": "div",
            "text": {
                "content": f"**运行ID**: {run_id}\n**数据模式**: {data_mode}\n**生成时间**: {generated_at}",
                "tag": "lark_md",
            },
        },
        {"tag": "hr"},
    ]

    for plan in risk_plans[:6]:  # limit cards
        ticker = plan.get("ticker", "?")
        action = plan.get("final_action", "?")
        blocks = plan.get("hard_blocks", [])
        block_str = "、".join(blocks) if blocks else "无"
        elements.append({
            "tag": "div",
            "text": {
                "content": f"**{ticker}**: {action} | 拦截: {block_str}",
                "tag": "lark_md",
            },
        })

    elements.append({"tag": "hr"})
    elements.append({
        "tag": "note",
        "elements": [{"tag": "plain_text", "content": "本报告不构成投资建议。所有计划均不可执行。"}],
    })

    return {
        "msg_type": "interactive",
        "card": {
            "header": {"title": {"content": title, "tag": "plain_text"}},
            "elements": elements,
        },
    }


class FeishuCardAdapter:
    """Sends Feishu card notifications."""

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

    def send(self, card_payload: dict, filename: str = "feishu_payload.json") -> dict:
        """Send or dry-run a Feishu card notification."""
        if not self._enabled:
            logger.info("FeishuCardAdapter: notifications disabled, skipping.")
            return {"status": "disabled", "dry_run": self._dry_run}

        feishu_card = _build_feishu_card(card_payload)
        payload_str = json.dumps(feishu_card, indent=2, ensure_ascii=False)

        if self._dry_run:
            written_path = self._write_payload(payload_str, filename)
            logger.info("FeishuCardAdapter: DRY-RUN — payload written to %s", written_path)
            return {"status": "dry_run", "path": str(written_path)}

        if not self._webhook_url:
            logger.warning("FeishuCardAdapter: no webhook URL configured, skipping send.")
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
            logger.info("FeishuCardAdapter: sent (HTTP %d) — URL redacted", status_code)
            return {"status": "sent", "http_status": status_code}
        except Exception as exc:
            logger.warning("FeishuCardAdapter: send failed (%s) — continuing pipeline", exc)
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
