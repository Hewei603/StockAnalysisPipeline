"""BrokerAdapter protocol for Cyborg-Quant-Pipeline."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.schemas import RiskAdjustedTradePlan


class BrokerAdapter(ABC):
    """Abstract broker adapter. All broker interactions must go through this interface."""

    @property
    @abstractmethod
    def adapter_name(self) -> str: ...

    @property
    def supports_live_trading(self) -> bool:
        return False

    @abstractmethod
    def submit_plan(self, plan: RiskAdjustedTradePlan, **kwargs: Any) -> dict: ...

    @abstractmethod
    def health_check(self) -> dict: ...
