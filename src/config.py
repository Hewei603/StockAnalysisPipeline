"""Configuration loader for Cyborg-Quant-Pipeline.

Reads from .env if present, falls back to YAML config, then safe defaults.

Precedence: CLI args > env vars > .env > YAML > safe defaults

Deterministic test mode
-----------------------
Set FIXED_NOW=2026-01-15T20:00:00Z (ISO-8601 UTC) in the environment to pin
the "current time" returned by get_now(). This makes output paths reproducible
across test runs without touching the filesystem clock.

Alternatively set RUN_DATE=2026-01-15 to pin just the date portion; get_now()
will return midnight UTC on that date.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

# Load .env from project root (the directory containing this file's parent)
_root = Path(__file__).parent.parent
_env_path = _root / ".env"
if _env_path.exists():
    load_dotenv(_env_path)


def _load_yaml_config() -> dict:
    """Load YAML config from config/local.yaml then config/default.yaml."""
    try:
        import yaml
    except ImportError:
        return {}
    cfg: dict = {}
    default_yaml = _root / "config" / "default.yaml"
    local_yaml = _root / "config" / "local.yaml"
    for path in [default_yaml, local_yaml]:
        if path.exists():
            try:
                with open(path, encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                cfg = _deep_merge(cfg, data)
            except Exception:
                pass
    return cfg


def _deep_merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


_yaml_cfg = _load_yaml_config()


def _yaml_get(section: str, key: str, default: Any) -> Any:
    return _yaml_cfg.get(section, {}).get(key, default)


def _bool(key: str, default: bool, yaml_section: str = "", yaml_key: str = "") -> bool:
    env_val = os.getenv(key)
    if env_val is not None:
        return env_val.lower() in ("1", "true", "yes")
    if yaml_section and yaml_key:
        yaml_val = _yaml_get(yaml_section, yaml_key, None)
        if yaml_val is not None:
            return bool(yaml_val)
    return default


def _float(key: str, default: float, yaml_section: str = "", yaml_key: str = "") -> float:
    env_val = os.getenv(key)
    if env_val is not None:
        try:
            return float(env_val)
        except ValueError:
            pass
    if yaml_section and yaml_key:
        yaml_val = _yaml_get(yaml_section, yaml_key, None)
        if yaml_val is not None:
            try:
                return float(yaml_val)
            except (ValueError, TypeError):
                pass
    return default


def _int(key: str, default: int, yaml_section: str = "", yaml_key: str = "") -> int:
    env_val = os.getenv(key)
    if env_val is not None:
        try:
            return int(env_val)
        except ValueError:
            pass
    if yaml_section and yaml_key:
        yaml_val = _yaml_get(yaml_section, yaml_key, None)
        if yaml_val is not None:
            try:
                return int(yaml_val)
            except (ValueError, TypeError):
                pass
    return default


def _str(key: str, default: str, yaml_section: str = "", yaml_key: str = "") -> str:
    env_val = os.getenv(key)
    if env_val is not None:
        return env_val
    if yaml_section and yaml_key:
        yaml_val = _yaml_get(yaml_section, yaml_key, None)
        if yaml_val is not None:
            return str(yaml_val)
    return default


def get_now() -> datetime:
    """Return current UTC datetime.

    If FIXED_NOW env var is set (ISO-8601 with Z or +00:00), return that fixed
    instant instead. If RUN_DATE is set (YYYY-MM-DD), return midnight UTC on
    that date. This enables fully deterministic test output paths.
    """
    fixed = os.getenv("FIXED_NOW", "").strip()
    if fixed:
        try:
            dt = datetime.fromisoformat(fixed.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc)
        except ValueError:
            pass  # fall through to real clock

    run_date = os.getenv("RUN_DATE", "").strip()
    if run_date:
        try:
            d = datetime.strptime(run_date, "%Y-%m-%d")
            return d.replace(tzinfo=timezone.utc)
        except ValueError:
            pass

    return datetime.now(timezone.utc)


class Config:
    APP_ENV: str = _str("APP_ENV", "local", "app", "env")

    # Safety flags — defaults are strict
    REPORT_ONLY: bool = _bool("REPORT_ONLY", True, "safety", "report_only")
    LIVE_TRADING_ENABLED: bool = _bool("LIVE_TRADING_ENABLED", False, "safety", "live_trading_enabled")
    PAPER_TRADING_ENABLED: bool = _bool("PAPER_TRADING_ENABLED", False, "safety", "paper_trading_enabled")

    # Real-data gates — all off by default (offline mock-only)
    REAL_DATA_ENABLED: bool = _bool("REAL_DATA_ENABLED", False, "data", "real_data_enabled")
    SEC_PROVIDER_ENABLED: bool = _bool("SEC_PROVIDER_ENABLED", False, "data", "sec_provider_enabled")
    YFINANCE_PROVIDER_ENABLED: bool = _bool("YFINANCE_PROVIDER_ENABLED", False, "data", "yfinance_provider_enabled")

    # SEC EDGAR settings
    SEC_USER_AGENT: str = _str(
        "SEC_USER_AGENT", "Cyborg-Quant-Pipeline research@example.com", "sec", "user_agent"
    )
    SEC_RATE_LIMIT_PER_SECOND: int = _int("SEC_RATE_LIMIT_PER_SECOND", 5, "sec", "rate_limit_per_second")
    SEC_CACHE_TTL_SECONDS: int = _int("SEC_CACHE_TTL_SECONDS", 86400, "sec", "cache_ttl_seconds")

    # yfinance settings
    YFINANCE_CACHE_TTL_SECONDS: int = _int("YFINANCE_CACHE_TTL_SECONDS", 900, "yfinance", "cache_ttl_seconds")
    YFINANCE_PRICE_MODE: str = _str("YFINANCE_PRICE_MODE", "RESEARCH_ONLY", "yfinance", "price_mode")

    # Cache directory
    DATA_CACHE_DIR: str = _str("DATA_CACHE_DIR", "data/cache", "data", "cache_dir")

    # Fail-closed: if real data fetch fails, abort rather than silently degrade
    REAL_DATA_FAIL_CLOSED: bool = _bool("REAL_DATA_FAIL_CLOSED", True, "data", "real_data_fail_closed")

    # Source trust overrides
    SOURCE_TRUST_SEC: str = os.getenv("SOURCE_TRUST_SEC", "HIGH")
    SOURCE_TRUST_YFINANCE: str = os.getenv("SOURCE_TRUST_YFINANCE", "RESEARCH_ONLY")
    SOURCE_TRUST_MOCK: str = os.getenv("SOURCE_TRUST_MOCK", "MOCK_ONLY")

    # Universe
    WATCHLIST: list[str] = [
        t.strip().upper()
        for t in _str("WATCHLIST", "TSLA,NVDA,AAPL,MSFT,SPY,QQQ", "universe", "watchlist").split(",")
        if t.strip()
    ]
    MAX_CANDIDATES: int = _int("MAX_CANDIDATES", 10, "universe", "max_candidates")

    # Risk thresholds
    MAX_MARGIN_USAGE_PCT: float = _float("MAX_MARGIN_USAGE_PCT", 0.35, "risk", "max_margin_usage_pct")
    MAX_NEW_POSITION_PCT: float = _float("MAX_NEW_POSITION_PCT", 0.02, "risk", "max_new_position_pct")
    MAX_SINGLE_NAME_EXPOSURE_PCT: float = _float("MAX_SINGLE_NAME_EXPOSURE_PCT", 0.08, "risk", "max_single_name_exposure_pct")
    MIN_CONFIDENCE_FOR_RISK_INCREASE: float = _float("MIN_CONFIDENCE_FOR_RISK_INCREASE", 0.70, "risk", "min_confidence_for_risk_increase")

    # Enterprise risk rules
    BLOCK_SHORT_SELLING: bool = _bool("BLOCK_SHORT_SELLING", True, "risk", "block_short_selling")
    BLOCK_OPTIONS: bool = _bool("BLOCK_OPTIONS", True, "risk", "block_options")
    BLOCK_LEVERAGED_ETF_BUY: bool = _bool("BLOCK_LEVERAGED_ETF_BUY", True, "risk", "block_leveraged_etf_buy")
    BLOCK_LOW_PRICE_STOCKS: bool = _bool("BLOCK_LOW_PRICE_STOCKS", True, "risk", "block_low_price_stocks")
    MIN_PRICE_FOR_BUY: float = _float("MIN_PRICE_FOR_BUY", 1.00, "risk", "min_price_for_buy")
    MAX_DAILY_TRADE_COUNT: int = _int("MAX_DAILY_TRADE_COUNT", 10, "risk", "max_daily_trade_count")
    CASH_BUFFER_MINIMUM: float = _float("CASH_BUFFER_MINIMUM", 1000.0, "risk", "cash_buffer_minimum")

    # Account defaults (used when CSV lacks metadata rows)
    DEFAULT_ACCOUNT_VALUE: float = _float("DEFAULT_ACCOUNT_VALUE", 100_000, "account", "default_account_value")
    DEFAULT_CASH: float = _float("DEFAULT_CASH", 20_000, "account", "default_cash")
    DEFAULT_BUYING_POWER: float = _float("DEFAULT_BUYING_POWER", 50_000, "account", "default_buying_power")
    DEFAULT_MARGIN_USED: float = _float("DEFAULT_MARGIN_USED", 10_000, "account", "default_margin_used")

    # Notifications
    NOTIFICATIONS_ENABLED: bool = _bool("NOTIFICATIONS_ENABLED", False, "notifications", "enabled")
    NOTIFICATION_DRY_RUN: bool = _bool("NOTIFICATION_DRY_RUN", True, "notifications", "dry_run")
    GENERIC_WEBHOOK_URL: str = _str("GENERIC_WEBHOOK_URL", "", "notifications", "generic_webhook_url")
    FEISHU_WEBHOOK_URL: str = _str("FEISHU_WEBHOOK_URL", "", "notifications", "feishu_webhook_url")

    # Paper trading
    PAPER_ORDER_REQUIRES_APPROVAL: bool = _bool("PAPER_ORDER_REQUIRES_APPROVAL", True, "paper_trading", "order_requires_approval")

    # Reasoning
    TRADINGAGENTS_ENABLED: bool = _bool("TRADINGAGENTS_ENABLED", False, "reasoning", "tradingagents_enabled")

    # LLM settings — disabled by default, no LLM SDK required
    LLM_ENABLED: bool = _bool("LLM_ENABLED", False, "llm", "enabled")
    LLM_PROVIDER: str = _str("LLM_PROVIDER", "fake", "llm", "provider")
    LLM_MODEL: str = _str("LLM_MODEL", "fake-evidence-bound", "llm", "model")
    LLM_TEMPERATURE: float = _float("LLM_TEMPERATURE", 0.0, "llm", "temperature")
    LLM_TIMEOUT_SECONDS: int = _int("LLM_TIMEOUT_SECONDS", 60, "llm", "timeout_seconds")
    LLM_REQUIRE_EVIDENCE: bool = _bool("LLM_REQUIRE_EVIDENCE", True, "llm", "require_evidence")
    LLM_FALLBACK_TO_MOCK: bool = _bool("LLM_FALLBACK_TO_MOCK", True, "llm", "fallback_to_mock")

    # Approval
    APPROVAL_SECRET: str = _str("APPROVAL_SECRET", "", "approval", "secret")
    APPROVAL_TOKEN_TTL_SECONDS: int = _int("APPROVAL_TOKEN_TTL_SECONDS", 3600, "approval", "token_ttl_seconds")

    def as_safe_dict(self) -> dict:
        """Return config without secrets (safe for logging)."""
        return {
            "APP_ENV": self.APP_ENV,
            "REPORT_ONLY": self.REPORT_ONLY,
            "LIVE_TRADING_ENABLED": self.LIVE_TRADING_ENABLED,
            "PAPER_TRADING_ENABLED": self.PAPER_TRADING_ENABLED,
            "REAL_DATA_ENABLED": self.REAL_DATA_ENABLED,
            "SEC_PROVIDER_ENABLED": self.SEC_PROVIDER_ENABLED,
            "YFINANCE_PROVIDER_ENABLED": self.YFINANCE_PROVIDER_ENABLED,
            "DATA_CACHE_DIR": self.DATA_CACHE_DIR,
            "WATCHLIST": self.WATCHLIST,
            "MAX_CANDIDATES": self.MAX_CANDIDATES,
            "MAX_MARGIN_USAGE_PCT": self.MAX_MARGIN_USAGE_PCT,
            "MAX_NEW_POSITION_PCT": self.MAX_NEW_POSITION_PCT,
            "MAX_SINGLE_NAME_EXPOSURE_PCT": self.MAX_SINGLE_NAME_EXPOSURE_PCT,
            "MIN_CONFIDENCE_FOR_RISK_INCREASE": self.MIN_CONFIDENCE_FOR_RISK_INCREASE,
            "DEFAULT_ACCOUNT_VALUE": self.DEFAULT_ACCOUNT_VALUE,
            "BLOCK_SHORT_SELLING": self.BLOCK_SHORT_SELLING,
            "BLOCK_OPTIONS": self.BLOCK_OPTIONS,
            "BLOCK_LEVERAGED_ETF_BUY": self.BLOCK_LEVERAGED_ETF_BUY,
            "BLOCK_LOW_PRICE_STOCKS": self.BLOCK_LOW_PRICE_STOCKS,
            "MIN_PRICE_FOR_BUY": self.MIN_PRICE_FOR_BUY,
            "NOTIFICATIONS_ENABLED": self.NOTIFICATIONS_ENABLED,
            "NOTIFICATION_DRY_RUN": self.NOTIFICATION_DRY_RUN,
            "TRADINGAGENTS_ENABLED": self.TRADINGAGENTS_ENABLED,
        }


config = Config()


def validate_config(cfg: Config) -> list[str]:
    """Validate config for dangerous flag combinations. Returns list of errors."""
    errors: list[str] = []
    if cfg.LIVE_TRADING_ENABLED:
        errors.append("LIVE_TRADING_ENABLED=true is not allowed in MVP")
    if cfg.LIVE_TRADING_ENABLED and not cfg.APPROVAL_SECRET:
        errors.append("LIVE_TRADING_ENABLED requires APPROVAL_SECRET")
    if cfg.PAPER_TRADING_ENABLED and not cfg.REPORT_ONLY:
        errors.append("PAPER_TRADING_ENABLED with REPORT_ONLY=false is risky")
    if cfg.NOTIFICATIONS_ENABLED and not cfg.NOTIFICATION_DRY_RUN:
        if not cfg.GENERIC_WEBHOOK_URL and not cfg.FEISHU_WEBHOOK_URL:
            errors.append("NOTIFICATIONS_ENABLED=true with live mode but no webhook URL")
    return errors


def sanitized_config_summary(cfg: Config) -> dict:
    """Return config dict with secrets redacted."""
    from src.core.redaction import redact_dict
    raw = cfg.as_safe_dict()
    raw["GENERIC_WEBHOOK_URL"] = cfg.GENERIC_WEBHOOK_URL
    raw["FEISHU_WEBHOOK_URL"] = cfg.FEISHU_WEBHOOK_URL
    raw["APPROVAL_SECRET"] = cfg.APPROVAL_SECRET
    return redact_dict(raw)
