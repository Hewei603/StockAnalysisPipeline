"""Formal plugin protocol base classes for Cyborg-Quant-Pipeline."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class PluginBase(ABC):
    @property
    @abstractmethod
    def plugin_name(self) -> str: ...

    @property
    @abstractmethod
    def plugin_version(self) -> str: ...

    @property
    def safe_default_enabled(self) -> bool:
        return False

    @property
    def requires_network(self) -> bool:
        return False

    @property
    def requires_secrets(self) -> bool:
        return False

    @abstractmethod
    def health_check(self) -> dict: ...


class DataProviderPlugin(PluginBase):
    @property
    @abstractmethod
    def provider_type(self) -> str: ...

    @property
    @abstractmethod
    def data_mode(self) -> str: ...

    @property
    @abstractmethod
    def source_trust(self) -> str: ...


class MarketDataProviderPlugin(DataProviderPlugin):
    pass


class FilingProviderPlugin(DataProviderPlugin):
    pass


class NewsProviderPlugin(DataProviderPlugin):
    pass


class SocialProviderPlugin(DataProviderPlugin):
    pass


class ReasoningAdapterPlugin(PluginBase):
    @property
    @abstractmethod
    def adapter_type(self) -> str: ...


class RiskRulePlugin(PluginBase):
    @property
    @abstractmethod
    def rule_code(self) -> str: ...

    @property
    @abstractmethod
    def rule_description_zh(self) -> str: ...


class NotificationAdapterPlugin(PluginBase):
    @property
    @abstractmethod
    def adapter_type(self) -> str: ...


class BrokerAdapterPlugin(PluginBase):
    @property
    @abstractmethod
    def adapter_type(self) -> str: ...

    @property
    def supports_live_trading(self) -> bool:
        return False


class ReportRendererPlugin(PluginBase):
    @property
    @abstractmethod
    def renderer_type(self) -> str: ...
