"""Pydantic v2 contracts for Cyborg-Quant-Pipeline.

schema_version follows semver: bump MINOR on backward-compatible additions,
MAJOR on breaking changes. DailyRunResult carries the version for every run.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator

SCHEMA_VERSION = "1.0.0-rc1"


class DataMode(str, Enum):
    LIVE = "LIVE"
    CACHED = "CACHED"
    MOCK = "MOCK"
    DEGRADED = "DEGRADED"


class TradeAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    TRIM = "TRIM"
    ADD = "ADD"
    WATCH = "WATCH"
    NO_TRADE = "NO_TRADE"


class SourceType(str, Enum):
    PRICE = "PRICE"
    NEWS = "NEWS"
    SEC = "SEC"
    SOCIAL = "SOCIAL"
    BROKER = "BROKER"
    ACCOUNT = "ACCOUNT"
    MOCK = "MOCK"
    MANUAL = "MANUAL"


class SourceTrust(str, Enum):
    HIGH = "HIGH"                    # authoritative primary source (SEC EDGAR)
    MEDIUM = "MEDIUM"                # generally reliable but unverified
    LOW = "LOW"                      # unverified or potentially stale
    RESEARCH_ONLY = "RESEARCH_ONLY"  # never drives executable trades (yfinance)
    MOCK_ONLY = "MOCK_ONLY"          # deterministic mock; MVP only
    UNKNOWN = "UNKNOWN"


class ProviderType(str, Enum):
    PRICE = "PRICE"
    NEWS = "NEWS"
    SEC = "SEC"
    SOCIAL = "SOCIAL"
    ACCOUNT = "ACCOUNT"
    REASONING = "REASONING"
    RISK = "RISK"
    NOTIFY = "NOTIFY"
    EXECUTE = "EXECUTE"
    MOCK = "MOCK"


class Position(BaseModel):
    ticker: str
    quantity: float
    market_value: float
    cost_basis: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_pct: Optional[float] = None
    side: str = "LONG"

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()

    @field_validator("quantity", "market_value")
    @classmethod
    def non_negative(cls, v: float) -> float:
        if v < 0:
            raise ValueError("must be non-negative")
        return v


class AccountSnapshot(BaseModel):
    account_id: str
    exported_at: datetime
    account_value: float
    cash: float
    buying_power: float
    margin_used: float
    maintenance_margin: Optional[float] = None
    positions: list[Position]
    source_csv_path: str
    data_mode: DataMode


class MarketSnapshot(BaseModel):
    ticker: str
    last_price: float
    prev_close: Optional[float] = None
    change_pct: Optional[float] = None
    volume: Optional[int] = None
    avg_volume_20d: Optional[int] = None
    ma50: Optional[float] = None
    atr_14: Optional[float] = None
    data_mode: DataMode
    fetched_at: datetime
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()

    @field_validator("last_price")
    @classmethod
    def price_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("last_price must be positive")
        return v


class NewsEvent(BaseModel):
    ticker: str
    headline: str
    summary: str
    source: str
    published_at: datetime
    importance_score: float = Field(ge=0.0, le=1.0)
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    evidence_url: Optional[str] = None
    data_mode: DataMode
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class SocialEvent(BaseModel):
    author: str
    text_summary: str
    mentioned_tickers: list[str]
    published_at: datetime
    importance_score: float = Field(ge=0.0, le=1.0)
    evidence_url: Optional[str] = None
    data_mode: DataMode
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("mentioned_tickers")
    @classmethod
    def tickers_uppercase(cls, v: list[str]) -> list[str]:
        return [t.upper() for t in v]


class FilingEvent(BaseModel):
    ticker: str
    form_type: str
    filed_at: datetime
    summary: str
    risk_flags: list[str]
    evidence_url: Optional[str] = None
    data_mode: DataMode
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class CandidateTicker(BaseModel):
    ticker: str
    reason: str
    event_score: float
    liquidity_score: float
    already_held: bool
    should_analyze: bool

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class RawSourceRecord(BaseModel):
    """Audit record for a single raw data fetch from an external source."""
    source_type: SourceType
    source_name: str
    source_trust: SourceTrust
    url: Optional[str] = None
    fetched_at: datetime
    data_mode: DataMode
    cache_path: Optional[str] = None
    raw_payload_hash: Optional[str] = None  # SHA256 hex of the raw bytes


class TickerResearchPacket(BaseModel):
    ticker: str
    account_position: Optional[Position] = None
    market_snapshot: MarketSnapshot
    news_events: list[NewsEvent]
    social_events: list[SocialEvent]
    filing_events: list[FilingEvent]
    candidate_reason: str
    data_quality_score: float = Field(ge=0.0, le=1.0)
    data_mode: DataMode
    source_records: list[RawSourceRecord] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class DebateRound(BaseModel):
    round_index: int
    bull_argument: str
    bear_argument: str
    judge_comment: str


class AIDebateSignal(BaseModel):
    ticker: str
    action: TradeAction
    confidence: float = Field(ge=0.0, le=1.0)
    time_horizon: str
    bull_case: list[str]
    bear_case: list[str]
    key_catalysts: list[str]
    invalidation_conditions: list[str]
    debate_log: list[DebateRound]
    raw_ai_notional: float = Field(ge=0.0)
    data_mode: DataMode
    evidence_ids: list[str] = Field(default_factory=list)

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class RiskAdjustedTradePlan(BaseModel):
    ticker: str
    original_action: TradeAction
    final_action: TradeAction
    original_notional: float = Field(ge=0.0)
    risk_adjusted_notional: float = Field(ge=0.0)
    risk_warnings: list[str]
    hard_blocks: list[str]
    requires_human_approval: bool
    executable: bool
    explanation: str

    @field_validator("ticker")
    @classmethod
    def ticker_uppercase(cls, v: str) -> str:
        return v.upper()


class EvidenceItem(BaseModel):
    """A single auditable evidence record linking data to its source."""
    evidence_id: str
    ticker: Optional[str] = None
    source_type: SourceType
    source_name: str
    source_trust: SourceTrust
    data_mode: DataMode
    fetched_at: datetime
    published_at: Optional[datetime] = None
    url: Optional[str] = None
    cache_path: Optional[str] = None
    raw_payload_hash: Optional[str] = None
    summary: str
    provider_name: Optional[str] = None
    provider_health_status: Optional[str] = None


class EvidenceManifest(BaseModel):
    """Per-run manifest of all evidence items."""
    schema_version: str = SCHEMA_VERSION
    run_id: str
    generated_at: datetime
    evidence_items: list[EvidenceItem] = Field(default_factory=list)


class CacheItem(BaseModel):
    """Audit record for a single cache entry."""
    provider_name: str
    provider_type: str
    key: str
    cache_path: str
    exists: bool
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    ttl_seconds: Optional[int] = None
    is_expired: bool
    data_mode: DataMode
    source_trust: SourceTrust
    payload_hash: Optional[str] = None
    payload_bytes: Optional[int] = None


class CacheManifest(BaseModel):
    """Per-run manifest of all cache entries accessed."""
    schema_version: str = SCHEMA_VERSION
    run_id: str
    generated_at: datetime
    cache_items: list[CacheItem] = Field(default_factory=list)


class ProviderHealthReport(BaseModel):
    """Summary of a single data provider's health for this run."""
    provider_name: str
    provider_type: str              # e.g. "mock", "yfinance", "sec_edgar"
    data_mode: DataMode
    status: str                     # "ok" | "degraded" | "error"
    tickers_served: list[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    source_trust: SourceTrust = SourceTrust.UNKNOWN
    fetched_at: Optional[datetime] = None
    cache_hit: bool = False
    cache_path: Optional[str] = None
    records_returned: Optional[int] = None


class RunMetadata(BaseModel):
    """Structured run-level metadata attached to every DailyRunResult."""
    schema_version: str
    run_id: str
    generated_at: datetime
    app_env: str
    report_only: bool
    live_trading_enabled: bool
    paper_trading_enabled: bool
    data_mode: DataMode
    provider_names: list[str]
    replay_mode: bool = False
    replayed_from_run_id: Optional[str] = None
    replayed_at: Optional[datetime] = None


class DailyRunResult(BaseModel):
    schema_version: str = SCHEMA_VERSION
    run_id: str
    generated_at: datetime
    run_metadata: Optional[RunMetadata] = None
    account_snapshot: AccountSnapshot
    candidates: list[CandidateTicker]
    research_packets: list[TickerResearchPacket]
    debate_signals: list[AIDebateSignal]
    risk_plans: list[RiskAdjustedTradePlan]
    provider_health: list[ProviderHealthReport] = Field(default_factory=list)
    report_markdown_path: str
    card_payload_path: str
    data_mode: DataMode
    external_manifest_path: Optional[str] = None
    evidence_manifest_path: Optional[str] = None
    cache_manifest_path: Optional[str] = None
    dashboard_path: Optional[str] = None
    metrics_path: Optional[str] = None
    health_path: Optional[str] = None
    decision_journal_path: Optional[str] = None
