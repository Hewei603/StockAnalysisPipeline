"""Deterministic mock bull/bear debate adapter.

Uses only facts from the TickerResearchPacket. No LLM calls.
Simulates 2 debate rounds with bull agent, bear agent, and neutral judge.
Evidence IDs from the packet are propagated into the AIDebateSignal.
"""
from __future__ import annotations

from src.reasoning_layer.base import DebateAdapter
from src.schemas import (
    AIDebateSignal,
    DataMode,
    DebateRound,
    TickerResearchPacket,
    TradeAction,
)


def _avg_sentiment(packet: TickerResearchPacket) -> float:
    scores = [n.sentiment_score for n in packet.news_events]
    scores += [s.importance_score * 0.5 - 0.25 for s in packet.social_events]
    return sum(scores) / len(scores) if scores else 0.0


def _avg_importance(packet: TickerResearchPacket) -> float:
    scores = [n.importance_score for n in packet.news_events]
    scores += [s.importance_score for s in packet.social_events]
    return sum(scores) / len(scores) if scores else 0.0


def _collect_risk_flags(packet: TickerResearchPacket) -> list[str]:
    flags: list[str] = []
    for f in packet.filing_events:
        flags.extend(f.risk_flags)
    return flags


def _first_evd(ids: list[str], fallback: str) -> str:
    return ids[0] if ids else fallback


class MockDebateAdapter(DebateAdapter):
    """Deterministic rule-based bull/bear debate. Always exactly 2 rounds."""

    def analyze(self, packet: TickerResearchPacket) -> AIDebateSignal:
        ticker = packet.ticker
        avg_sent = _avg_sentiment(packet)
        avg_imp = _avg_importance(packet)
        risk_flags = _collect_risk_flags(packet)
        dq = packet.data_quality_score

        # Collect all evidence IDs from the packet (market + news + social + filings)
        evidence_ids: list[str] = list(packet.evidence_ids)
        for ev in packet.news_events:
            evidence_ids.extend(ev.evidence_ids)
        for ev in packet.social_events:
            evidence_ids.extend(ev.evidence_ids)
        for ev in packet.filing_events:
            evidence_ids.extend(ev.evidence_ids)
        evidence_ids.extend(packet.market_snapshot.evidence_ids)
        # Deduplicate while preserving order
        seen: set[str] = set()
        unique_evd: list[str] = []
        for eid in evidence_ids:
            if eid not in seen:
                seen.add(eid)
                unique_evd.append(eid)

        no_evidence = len(unique_evd) == 0
        evd_ref = unique_evd[0] if unique_evd else "无证据"
        evd_ref2 = unique_evd[1] if len(unique_evd) > 1 else evd_ref

        bull_case: list[str] = []
        bear_case: list[str] = []
        key_catalysts: list[str] = []
        invalidation_conditions: list[str] = []

        for news in packet.news_events:
            evd = news.evidence_ids[0] if news.evidence_ids else evd_ref
            if news.sentiment_score > 0.3:
                bull_case.append(f"基于证据 {evd}：利好新闻: {news.headline}")
                key_catalysts.append(news.headline)
            elif news.sentiment_score < -0.3:
                bear_case.append(f"基于证据 {evd}：利空新闻: {news.headline}")
                invalidation_conditions.append(f"若 {news.headline} 持续恶化")

        for flag in risk_flags:
            bear_case.append(f"基于证据 {evd_ref2}：监管/风控警示: {flag}")
            invalidation_conditions.append(f"风控标记触发: {flag}")

        if packet.account_position:
            pnl_pct = packet.account_position.unrealized_pnl_pct or 0.0
            mkt_evd = packet.market_snapshot.evidence_ids
            mkt_ref = mkt_evd[0] if mkt_evd else evd_ref
            if pnl_pct > 10:
                bear_case.append(f"基于证据 {mkt_ref}：浮盈 {pnl_pct:.1f}% 过高，注意均值回归风险")
            elif pnl_pct > 0:
                bull_case.append(f"基于证据 {mkt_ref}：持仓浮盈 {pnl_pct:.1f}%，趋势持续中")

        if dq < 0.5:
            bear_case.append("数据质量评分偏低，分析可信度受限")

        if no_evidence:
            bear_case.append("警告：本分析无关联证据链，可信度存疑")

        if not bull_case:
            bull_case = [f"基于证据 {evd_ref}：{ticker} 无明显利多催化剂，维持观望"]
        if not bear_case:
            bear_case = [f"基于证据 {evd_ref}：{ticker} 无明显利空信号，但估值需持续跟踪"]

        round1 = DebateRound(
            round_index=1,
            bull_argument=f"[多头第1轮] {bull_case[0]}",
            bear_argument=f"[空头第1轮] {bear_case[0]}",
            judge_comment=(
                f"[裁判第1轮] 双方论点均有依据。"
                f"平均情绪分: {avg_sent:.2f}，事件重要性: {avg_imp:.2f}。"
                f"证据数量: {len(unique_evd)}。"
            ),
        )
        round2 = DebateRound(
            round_index=2,
            bull_argument=(
                f"[多头第2轮] 综合来看，{ticker} 中期基本面"
                f"{'偏正面' if avg_sent > 0 else '偏负面'}。"
            ),
            bear_argument=(
                f"[空头第2轮] 风险标记 {len(risk_flags)} 项，"
                f"数据质量 {dq:.2f}，建议保守对待。"
            ),
            judge_comment=(
                f"[裁判第2轮] 综合辩论结果："
                f"{'多头略占优，但需风控确认' if avg_sent > 0 else '空头占优，建议谨慎'}。"
                f"证据ID范围: {evd_ref} ~ {unique_evd[-1] if unique_evd else '无'}。"
            ),
        )

        action, confidence = self._score_action(
            avg_sent, avg_imp, risk_flags, dq, packet.account_position is not None
        )

        raw_notional = round(avg_imp * 5000, 2)

        return AIDebateSignal(
            ticker=ticker,
            action=action,
            confidence=round(confidence, 4),
            time_horizon="2-4周",
            bull_case=bull_case,
            bear_case=bear_case,
            key_catalysts=key_catalysts or [f"{ticker} 等待新催化剂"],
            invalidation_conditions=invalidation_conditions or ["无明显失效条件"],
            debate_log=[round1, round2],
            raw_ai_notional=raw_notional,
            data_mode=packet.data_mode,
            evidence_ids=unique_evd,
        )

    @staticmethod
    def _score_action(
        avg_sent: float,
        avg_imp: float,
        risk_flags: list[str],
        dq: float,
        already_held: bool,
    ) -> tuple[TradeAction, float]:
        """Map sentiment/importance/flags to a deterministic action + confidence."""
        penalty = len(risk_flags) * 0.08
        base_confidence = min(0.95, max(0.10, dq * 0.5 + avg_imp * 0.3 + avg_sent * 0.2))
        confidence = max(0.10, base_confidence - penalty)

        if dq < 0.3:
            return TradeAction.NO_TRADE, confidence
        if avg_sent > 0.5 and avg_imp > 0.6 and not risk_flags:
            return (TradeAction.ADD if already_held else TradeAction.BUY), confidence
        if avg_sent > 0.2 and already_held:
            return TradeAction.HOLD, confidence
        if avg_sent < -0.3 or len(risk_flags) >= 2:
            return (TradeAction.TRIM if already_held else TradeAction.WATCH), confidence
        if avg_sent < 0:
            return TradeAction.WATCH, confidence
        return TradeAction.HOLD, confidence
