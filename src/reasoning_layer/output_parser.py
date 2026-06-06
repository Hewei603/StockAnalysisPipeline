"""Parse and validate AIDebateSignal JSON output from LLM."""
from __future__ import annotations

import json
import logging

from src.schemas import AIDebateSignal, DataMode, DebateRound, TradeAction

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {a.value for a in TradeAction}
_VALID_MODES = {m.value for m in DataMode}


def parse_llm_output(raw: str, ticker: str, packet_data_mode: DataMode) -> AIDebateSignal | None:
    """Parse raw LLM output into AIDebateSignal. Returns None on parse failure."""
    try:
        # Strip markdown code fences if present
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning("Failed to parse LLM JSON output: %s", e)
        return None

    try:
        # Normalize and validate action
        action_str = str(data.get("action", "NO_TRADE")).upper()
        if action_str not in _VALID_ACTIONS:
            action_str = "NO_TRADE"
        action = TradeAction(action_str)

        # Normalize data_mode — always use packet's data_mode for trust
        data_mode = packet_data_mode

        confidence = float(data.get("confidence", 0.5))
        confidence = max(0.0, min(1.0, confidence))

        raw_notional = float(data.get("raw_ai_notional", 0.0))
        raw_notional = max(0.0, raw_notional)

        debate_log_raw = data.get("debate_log", [])
        debate_log = []
        for i, rd in enumerate(debate_log_raw):
            if isinstance(rd, dict):
                debate_log.append(DebateRound(
                    round_index=int(rd.get("round_index", i + 1)),
                    bull_argument=str(rd.get("bull_argument", "")),
                    bear_argument=str(rd.get("bear_argument", "")),
                    judge_comment=str(rd.get("judge_comment", "")),
                ))

        if not debate_log:
            debate_log = [DebateRound(
                round_index=1,
                bull_argument="LLM未提供辩论轮次",
                bear_argument="LLM未提供辩论轮次",
                judge_comment="LLM未提供辩论轮次",
            )]

        return AIDebateSignal(
            ticker=data.get("ticker", ticker).upper(),
            action=action,
            confidence=round(confidence, 4),
            time_horizon=str(data.get("time_horizon", "2-4周")),
            bull_case=list(data.get("bull_case", [])),
            bear_case=list(data.get("bear_case", [])),
            key_catalysts=list(data.get("key_catalysts", [])),
            invalidation_conditions=list(data.get("invalidation_conditions", [])),
            debate_log=debate_log,
            raw_ai_notional=raw_notional,
            data_mode=data_mode,
            evidence_ids=list(data.get("evidence_ids", [])),
        )
    except Exception as e:
        logger.warning("Failed to construct AIDebateSignal from LLM output: %s", e)
        return None
