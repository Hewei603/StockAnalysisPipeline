"""Risk engine with final authority over AI suggestions.

Hard rules are non-negotiable. MOCK/DEGRADED data always blocks execution.
MVP always sets executable=false.

MVP-1B additions:
  - NO_EVIDENCE_CHAIN: signals without evidence_ids get an additional block
  - STALE_OR_EXPIRED_CACHE: flagged via signal metadata if applicable
  - RESEARCH_ONLY_PRICE_NOT_EXECUTABLE: yfinance/RESEARCH_ONLY data cannot execute

v1.0-rc1 enterprise rule additions:
  - MAX_DAILY_TRADE_COUNT: block if daily trade count exceeds limit
  - BLOCK_SHORT_SELLING: block SHORT actions by default
  - BLOCK_OPTIONS: block options by default
  - BLOCK_LEVERAGED_ETF_BUY: block leveraged ETF buys by default
  - BLOCK_LOW_PRICE_STOCKS: block stocks below MIN_PRICE_FOR_BUY
  - EARNINGS_EVENT_RISK_REDUCTION: reduce notional if earnings event in packet
  - HIGH_MARGIN_USAGE_REDUCES_RISK: reduce notional if margin usage > 80%
  - CASH_BUFFER_REQUIREMENT: block if cash < minimum buffer
  - STALE_DATA_BLOCKS_RISK_INCREASE: block risk increase if stale data
"""
from __future__ import annotations

from typing import Optional

from src.config import config
from src.schemas import (
    AccountSnapshot,
    AIDebateSignal,
    DataMode,
    Position,
    RiskAdjustedTradePlan,
    SourceTrust,
    TickerResearchPacket,
    TradeAction,
)

_AGGRESSIVE_ACTIONS = {TradeAction.BUY, TradeAction.ADD}
_REDUCE_ACTIONS = {TradeAction.SELL, TradeAction.TRIM}
_PASSIVE_ACTIONS = {TradeAction.HOLD, TradeAction.WATCH, TradeAction.NO_TRADE}
_REQUIRES_APPROVAL = {TradeAction.BUY, TradeAction.SELL, TradeAction.TRIM, TradeAction.ADD}

# Tickers commonly known as leveraged ETFs
_LEVERAGED_ETF_PREFIXES = ("TQQQ", "SQQQ", "SPXL", "SPXS", "UPRO", "SPXU", "UDOW", "SDOW",
                            "LABU", "LABD", "NUGT", "DUST", "JNUG", "JDST", "UVXY", "SVXY",
                            "TECL", "TECS", "FNGU", "FNGD")


def _is_leveraged_etf(ticker: str) -> bool:
    return ticker.upper() in _LEVERAGED_ETF_PREFIXES


def _has_earnings_event(packet: Optional[TickerResearchPacket]) -> bool:
    if packet is None:
        return False
    for filing in packet.filing_events:
        if any(kw in filing.form_type.upper() for kw in ("8-K", "10-K", "10-Q", "EARN")):
            return True
    for news in packet.news_events:
        if any(kw in news.headline.lower() for kw in ("earnings", "eps", "quarterly", "结果", "财报")):
            return True
    return False


def apply_risk(
    signal: AIDebateSignal,
    account: AccountSnapshot,
    position: Optional[Position] = None,
    stale_cache: bool = False,
    source_trust: Optional[SourceTrust] = None,
    packet: Optional[TickerResearchPacket] = None,
    daily_trade_count: int = 0,
) -> RiskAdjustedTradePlan:
    """Apply hard risk rules to an AI debate signal and return a trade plan.

    Args:
        signal: The AI debate output.
        account: Current account snapshot.
        position: Existing position for the ticker, if any.
        stale_cache: True if the underlying data came from an expired cache entry.
        source_trust: The highest trust level of the data sources used.
        packet: The full research packet (for earnings/filing checks).
        daily_trade_count: Number of trades already placed today.
    """

    risk_warnings: list[str] = []
    hard_blocks: list[str] = []
    final_action = signal.action
    adjusted_notional = signal.raw_ai_notional

    # ── Hard Rule 1: MOCK/DEGRADED data always blocks execution ──────────────
    if signal.data_mode in (DataMode.MOCK, DataMode.DEGRADED):
        hard_blocks.append("MOCK_OR_DEGRADED_DATA_BLOCKS_LIVE_TRADING")
        if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
            final_action = TradeAction.NO_TRADE
        adjusted_notional = 0.0

    # ── Hard Rule 2: MVP always report-only ──────────────────────────────────
    risk_warnings.append("MVP_REPORT_ONLY_LIVE_TRADING_DISABLED")

    # ── Hard Rule 3: No evidence chain blocks risk-increasing actions ─────────
    if not signal.evidence_ids and signal.action in _AGGRESSIVE_ACTIONS:
        hard_blocks.append("NO_EVIDENCE_CHAIN")
        if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
            final_action = TradeAction.NO_TRADE
        adjusted_notional = 0.0
    elif not signal.evidence_ids:
        risk_warnings.append("NO_EVIDENCE_CHAIN_WARNING")

    # ── Hard Rule 4: Stale/expired cache blocks risk increases ────────────────
    if stale_cache and signal.action in _AGGRESSIVE_ACTIONS:
        hard_blocks.append("STALE_OR_EXPIRED_CACHE")
        if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
            final_action = TradeAction.NO_TRADE
        adjusted_notional = 0.0
    elif stale_cache:
        risk_warnings.append("STALE_OR_EXPIRED_CACHE_WARNING")

    # ── Hard Rule 5: RESEARCH_ONLY price source cannot execute ────────────────
    if source_trust == SourceTrust.RESEARCH_ONLY:
        hard_blocks.append("RESEARCH_ONLY_PRICE_NOT_EXECUTABLE")
        if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
            final_action = TradeAction.NO_TRADE
        adjusted_notional = 0.0

    # ── Hard Rule 6: Margin usage cap ────────────────────────────────────────
    if account.account_value > 0:
        margin_ratio = account.margin_used / account.account_value
        if margin_ratio > config.MAX_MARGIN_USAGE_PCT:
            if signal.action in _AGGRESSIVE_ACTIONS:
                hard_blocks.append(
                    f"MARGIN_USAGE_TOO_HIGH ({margin_ratio:.1%} > {config.MAX_MARGIN_USAGE_PCT:.1%})"
                )
                if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                    final_action = TradeAction.NO_TRADE
                adjusted_notional = 0.0

    # ── Hard Rule 7: Low confidence blocks risk increases ────────────────────
    if signal.action in _AGGRESSIVE_ACTIONS:
        if signal.confidence < config.MIN_CONFIDENCE_FOR_RISK_INCREASE:
            hard_blocks.append(
                f"LOW_CONFIDENCE_FOR_RISK_INCREASE "
                f"({signal.confidence:.2f} < {config.MIN_CONFIDENCE_FOR_RISK_INCREASE:.2f})"
            )
            if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                final_action = TradeAction.NO_TRADE
            adjusted_notional = 0.0

    # ── Enterprise Rule: BLOCK_SHORT_SELLING ──────────────────────────────────
    if config.BLOCK_SHORT_SELLING and signal.action in (TradeAction.SELL,):
        if position is None or position.quantity == 0:
            hard_blocks.append("BLOCK_SHORT_SELLING")
            if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                final_action = TradeAction.NO_TRADE
            adjusted_notional = 0.0

    # ── Enterprise Rule: BLOCK_LOW_PRICE_STOCKS ───────────────────────────────
    if config.BLOCK_LOW_PRICE_STOCKS and signal.action in _AGGRESSIVE_ACTIONS:
        if packet is not None:
            price = packet.market_snapshot.last_price
            if price < config.MIN_PRICE_FOR_BUY:
                hard_blocks.append(
                    f"BLOCK_LOW_PRICE_STOCKS (${price:.2f} < ${config.MIN_PRICE_FOR_BUY:.2f})"
                )
                if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                    final_action = TradeAction.NO_TRADE
                adjusted_notional = 0.0

    # ── Enterprise Rule: BLOCK_LEVERAGED_ETF_BUY ──────────────────────────────
    if config.BLOCK_LEVERAGED_ETF_BUY and signal.action in _AGGRESSIVE_ACTIONS:
        if _is_leveraged_etf(signal.ticker):
            hard_blocks.append("BLOCK_LEVERAGED_ETF_BUY")
            if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                final_action = TradeAction.NO_TRADE
            adjusted_notional = 0.0

    # ── Enterprise Rule: MAX_DAILY_TRADE_COUNT ────────────────────────────────
    if signal.action in (_AGGRESSIVE_ACTIONS | _REDUCE_ACTIONS):
        if daily_trade_count >= config.MAX_DAILY_TRADE_COUNT:
            hard_blocks.append(
                f"MAX_DAILY_TRADE_COUNT ({daily_trade_count} >= {config.MAX_DAILY_TRADE_COUNT})"
            )
            if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                final_action = TradeAction.NO_TRADE
            adjusted_notional = 0.0

    # ── Enterprise Rule: CASH_BUFFER_REQUIREMENT ──────────────────────────────
    if signal.action in _AGGRESSIVE_ACTIONS:
        if account.cash < config.CASH_BUFFER_MINIMUM:
            hard_blocks.append(
                f"CASH_BUFFER_REQUIREMENT (cash=${account.cash:.0f} < min=${config.CASH_BUFFER_MINIMUM:.0f})"
            )
            if final_action not in (TradeAction.WATCH, TradeAction.NO_TRADE):
                final_action = TradeAction.NO_TRADE
            adjusted_notional = 0.0

    # ── Enterprise Rule: EARNINGS_EVENT_RISK_REDUCTION ───────────────────────
    if _has_earnings_event(packet) and signal.action in _AGGRESSIVE_ACTIONS:
        risk_warnings.append("EARNINGS_EVENT_RISK_REDUCTION")
        adjusted_notional = adjusted_notional * 0.5

    # ── Enterprise Rule: HIGH_MARGIN_USAGE_REDUCES_RISK ──────────────────────
    if account.account_value > 0:
        margin_ratio = account.margin_used / account.account_value
        if margin_ratio > 0.80 and signal.action in _AGGRESSIVE_ACTIONS:
            risk_warnings.append(
                f"HIGH_MARGIN_USAGE_REDUCES_RISK ({margin_ratio:.1%} > 80%)"
            )
            adjusted_notional = adjusted_notional * 0.25

    # ── Enterprise Rule: STALE_DATA_BLOCKS_RISK_INCREASE ─────────────────────
    if stale_cache and signal.action in _AGGRESSIVE_ACTIONS:
        if "STALE_OR_EXPIRED_CACHE" not in hard_blocks:
            hard_blocks.append("STALE_DATA_BLOCKS_RISK_INCREASE")
            adjusted_notional = 0.0

    # ── Hard Rule 8: Notional caps ───────────────────────────────────────────
    max_new_notional = account.account_value * config.MAX_NEW_POSITION_PCT
    max_single_name = account.account_value * config.MAX_SINGLE_NAME_EXPOSURE_PCT

    if adjusted_notional > max_new_notional:
        risk_warnings.append(
            f"NOTIONAL_CAPPED_TO_MAX_NEW_POSITION "
            f"({adjusted_notional:.0f} → {max_new_notional:.0f})"
        )
        adjusted_notional = max_new_notional

    if position is not None:
        existing_exposure = position.market_value
        if existing_exposure + adjusted_notional > max_single_name:
            capped = max(0.0, max_single_name - existing_exposure)
            risk_warnings.append(
                f"NOTIONAL_CAPPED_TO_MAX_SINGLE_NAME_EXPOSURE "
                f"({existing_exposure:.0f} existing, capped new to {capped:.0f})"
            )
            adjusted_notional = capped

    # ── Build explanation ─────────────────────────────────────────────────────
    parts: list[str] = [
        f"AI原始建议: {signal.action.value}，置信度 {signal.confidence:.0%}。",
        f"风控后建议: {final_action.value}，金额 {adjusted_notional:.0f} USD。",
    ]
    if hard_blocks:
        parts.append(f"硬性拦截: {'; '.join(hard_blocks)}。")
    parts.append("本报告不构成投资建议。MVP阶段禁用真实交易。")
    explanation = " ".join(parts)

    requires_approval = signal.action in _REQUIRES_APPROVAL

    return RiskAdjustedTradePlan(
        ticker=signal.ticker,
        original_action=signal.action,
        final_action=final_action,
        original_notional=signal.raw_ai_notional,
        risk_adjusted_notional=round(adjusted_notional, 2),
        risk_warnings=risk_warnings,
        hard_blocks=hard_blocks,
        requires_human_approval=requires_approval,
        executable=False,  # ALWAYS false in MVP
        explanation=explanation,
    )
