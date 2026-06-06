"""Abstract debate adapter interface."""
from __future__ import annotations

from abc import ABC, abstractmethod

from src.schemas import AIDebateSignal, TickerResearchPacket


class DebateAdapter(ABC):
    """Base interface for all bull/bear debate adapters."""

    @abstractmethod
    def analyze(self, packet: TickerResearchPacket) -> AIDebateSignal:
        """Run debate analysis on a research packet and return a signal."""
        ...
