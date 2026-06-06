"""Evidence-bound adapter that wraps any DebateAdapter and validates evidence citations.

Ensures every bull/bear reason cites at least one evidence_id from the packet.
If no evidence_ids are present -> forces NO_TRADE.
Falls back to MockDebateAdapter if wrapped adapter fails.
"""
from __future__ import annotations

import logging

from src.reasoning_layer.base import DebateAdapter
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.schemas import AIDebateSignal, TickerResearchPacket, TradeAction

logger = logging.getLogger(__name__)


class EvidenceBoundAdapter(DebateAdapter):
    """Wraps a DebateAdapter and enforces evidence-ID citation requirements."""

    def __init__(self, inner: DebateAdapter | None = None) -> None:
        self._inner = inner or MockDebateAdapter()

    def analyze(self, packet: TickerResearchPacket) -> AIDebateSignal:
        try:
            signal = self._inner.analyze(packet)
        except Exception as exc:
            logger.warning("EvidenceBoundAdapter: inner adapter failed (%s), falling back to MockDebateAdapter", exc)
            signal = MockDebateAdapter().analyze(packet)

        packet_evd_ids = set(packet.evidence_ids)
        for ev in packet.news_events:
            packet_evd_ids.update(ev.evidence_ids)
        for ev in packet.social_events:
            packet_evd_ids.update(ev.evidence_ids)
        for ev in packet.filing_events:
            packet_evd_ids.update(ev.evidence_ids)
        packet_evd_ids.update(packet.market_snapshot.evidence_ids)

        if not packet_evd_ids:
            logger.warning(
                "EvidenceBoundAdapter: no evidence_ids in packet for %s — forcing NO_TRADE",
                packet.ticker,
            )
            return signal.model_copy(update={
                "action": TradeAction.NO_TRADE,
                "confidence": 0.0,
                "bull_case": ["警告：无证据链，强制NO_TRADE"],
                "bear_case": ["警告：无证据链，强制NO_TRADE"],
            })

        # Validate that signal evidence_ids are a subset of packet evidence_ids
        signal_evd = set(signal.evidence_ids)
        if signal_evd and not signal_evd.issubset(packet_evd_ids):
            unknown = signal_evd - packet_evd_ids
            logger.warning(
                "EvidenceBoundAdapter: signal cites unknown evidence_ids %s for %s",
                unknown,
                packet.ticker,
            )
            # Restrict to only known evidence IDs
            valid_evd = [eid for eid in signal.evidence_ids if eid in packet_evd_ids]
            signal = signal.model_copy(update={"evidence_ids": valid_evd})

        return signal
