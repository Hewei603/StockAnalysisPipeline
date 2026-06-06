"""TradingAgents adapter stub.

Attempts to detect whether TradingAgents is importable as a Python package.
Falls back to MockDebateAdapter if import is unsafe or dependencies are missing.

TRADINGAGENTS_ENABLED=false by default.
"""
from __future__ import annotations

import logging

from src.reasoning_layer.base import DebateAdapter
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.schemas import AIDebateSignal, TickerResearchPacket

logger = logging.getLogger(__name__)


def _tradingagents_importable() -> bool:
    """Return True only if TradingAgents can be safely imported as a Python package."""
    try:
        import importlib.util
        spec = importlib.util.find_spec("tradingagents")
        return spec is not None
    except Exception:
        return False


class TradingAgentsAdapter(DebateAdapter):
    """Wraps TradingAgents if available and enabled; otherwise falls back to MockDebateAdapter.

    In MVP, TradingAgents is never used directly because:
    1. It requires LangGraph and live LLM API keys.
    2. It makes real network calls to data providers.
    3. These violate MVP safety rules (no live network, no API keys).
    4. TRADINGAGENTS_ENABLED must be explicitly set to true.
    """

    def __init__(self) -> None:
        self._delegate: DebateAdapter = MockDebateAdapter()
        try:
            from src.config import config
            enabled = config.TRADINGAGENTS_ENABLED
        except Exception:
            enabled = False

        if not enabled:
            logger.info("TradingAgentsAdapter: TRADINGAGENTS_ENABLED=false; using MockDebateAdapter.")
        elif _tradingagents_importable():
            logger.info(
                "TradingAgentsAdapter: package detected but not used in MVP "
                "(requires LLM keys + live data). Falling back to MockDebateAdapter."
            )
        else:
            logger.info("TradingAgentsAdapter: not importable; using MockDebateAdapter.")

    def analyze(self, packet: TickerResearchPacket) -> AIDebateSignal:
        return self._delegate.analyze(packet)
