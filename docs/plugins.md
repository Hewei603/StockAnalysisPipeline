# Plugin Architecture

Cyborg-Quant-Pipeline uses a plugin protocol in `src/core/plugin.py`.

## Plugin base classes

- `PluginBase` — base for all plugins
- `DataProviderPlugin` — base for data providers
- `MarketDataProviderPlugin`, `FilingProviderPlugin`, `NewsProviderPlugin`, `SocialProviderPlugin`
- `ReasoningAdapterPlugin` — base for reasoning adapters
- `RiskRulePlugin` — base for risk rule plugins
- `NotificationAdapterPlugin` — base for notification adapters
- `BrokerAdapterPlugin` — base for broker adapters
- `ReportRendererPlugin` — base for report renderers

## Implementing a plugin

```python
from src.core.plugin import MarketDataProviderPlugin

class MyProvider(MarketDataProviderPlugin):
    @property
    def plugin_name(self) -> str: return "MyProvider"
    @property
    def plugin_version(self) -> str: return "1.0.0"
    @property
    def provider_type(self) -> str: return "PRICE"
    @property
    def data_mode(self) -> str: return "LIVE"
    @property
    def source_trust(self) -> str: return "RESEARCH_ONLY"
    def health_check(self) -> dict: return {"status": "ok"}
```

All plugins must implement `health_check()` which returns a dict with at least `{"status": "ok" | "degraded" | "error"}`.
