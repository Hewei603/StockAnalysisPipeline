"""Tests for plugin architecture base classes."""
from __future__ import annotations

import pytest
from src.core.plugin import (
    PluginBase,
    DataProviderPlugin,
    MarketDataProviderPlugin,
    FilingProviderPlugin,
    NewsProviderPlugin,
    SocialProviderPlugin,
    ReasoningAdapterPlugin,
    RiskRulePlugin,
    NotificationAdapterPlugin,
    BrokerAdapterPlugin,
    ReportRendererPlugin,
)


class ConcreteMarketProvider(MarketDataProviderPlugin):
    @property
    def plugin_name(self) -> str: return "TestMarket"
    @property
    def plugin_version(self) -> str: return "1.0.0"
    @property
    def provider_type(self) -> str: return "PRICE"
    @property
    def data_mode(self) -> str: return "MOCK"
    @property
    def source_trust(self) -> str: return "MOCK_ONLY"
    def health_check(self) -> dict: return {"status": "ok"}


class ConcreteRiskRule(RiskRulePlugin):
    @property
    def plugin_name(self) -> str: return "TestRule"
    @property
    def plugin_version(self) -> str: return "1.0.0"
    @property
    def rule_code(self) -> str: return "TEST_RULE"
    @property
    def rule_description_zh(self) -> str: return "测试规则"
    def health_check(self) -> dict: return {"status": "ok"}


class ConcreteBrokerAdapter(BrokerAdapterPlugin):
    @property
    def plugin_name(self) -> str: return "TestBroker"
    @property
    def plugin_version(self) -> str: return "1.0.0"
    @property
    def adapter_type(self) -> str: return "PAPER"
    def health_check(self) -> dict: return {"status": "ok"}


def test_market_provider_is_plugin_base():
    p = ConcreteMarketProvider()
    assert isinstance(p, PluginBase)
    assert isinstance(p, DataProviderPlugin)
    assert isinstance(p, MarketDataProviderPlugin)


def test_market_provider_defaults():
    p = ConcreteMarketProvider()
    assert p.safe_default_enabled is False
    assert p.requires_network is False
    assert p.requires_secrets is False


def test_risk_rule_plugin():
    r = ConcreteRiskRule()
    assert isinstance(r, PluginBase)
    assert r.rule_code == "TEST_RULE"
    assert r.rule_description_zh == "测试规则"


def test_broker_adapter_no_live_trading():
    b = ConcreteBrokerAdapter()
    assert b.supports_live_trading is False


def test_abstract_classes_cannot_instantiate():
    with pytest.raises(TypeError):
        PluginBase()  # type: ignore
    with pytest.raises(TypeError):
        DataProviderPlugin()  # type: ignore
    with pytest.raises(TypeError):
        BrokerAdapterPlugin()  # type: ignore


def test_isinstance_checks():
    p = ConcreteMarketProvider()
    assert isinstance(p, MarketDataProviderPlugin)
    assert isinstance(p, DataProviderPlugin)
    assert isinstance(p, PluginBase)
    # Not a filing provider
    assert not isinstance(p, FilingProviderPlugin)
