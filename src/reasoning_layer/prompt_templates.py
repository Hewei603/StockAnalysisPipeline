"""Prompt templates for evidence-bound LLM reasoning."""
from __future__ import annotations

SYSTEM_PROMPT = """你是一个量化研究分析助手。你的任务是分析股票研究数据包，进行多空辩论，并输出结构化的交易信号JSON。

重要规则:
1. 你的每个论点必须引用数据包中提供的evidence_id
2. 如果没有证据支持，不得建议买入或增仓
3. 输出必须是严格合法的JSON，不含任何额外文字
4. 所有通货金额单位为USD
5. 本分析仅供研究参考，不构成投资建议"""


def build_debate_prompt(packet_summary: dict) -> str:
    import json
    return f"""请分析以下股票研究数据包并进行多空辩论。

数据包摘要:
{json.dumps(packet_summary, ensure_ascii=False, indent=2)}

请输出以下JSON格式的交易信号（不含任何额外文字）:
{{
  "ticker": "<股票代码>",
  "action": "<BUY|SELL|HOLD|TRIM|ADD|WATCH|NO_TRADE>",
  "confidence": <0.0-1.0>,
  "time_horizon": "<时间范围>",
  "bull_case": ["<多头论点，必须引用evidence_id>", ...],
  "bear_case": ["<空头论点，必须引用evidence_id>", ...],
  "key_catalysts": ["<关键催化剂>", ...],
  "invalidation_conditions": ["<失效条件>", ...],
  "debate_log": [
    {{
      "round_index": 1,
      "bull_argument": "<多头论点>",
      "bear_argument": "<空头论点>",
      "judge_comment": "<裁判评语>"
    }}
  ],
  "raw_ai_notional": <建议金额USD>,
  "data_mode": "<MOCK|CACHED|LIVE|DEGRADED>",
  "evidence_ids": ["<引用的evidence_id列表>"]
}}"""


def build_packet_summary(packet) -> dict:
    """Build a concise summary dict from a TickerResearchPacket for LLM consumption."""
    return {
        "ticker": packet.ticker,
        "data_quality_score": packet.data_quality_score,
        "data_mode": packet.data_mode.value,
        "evidence_ids": packet.evidence_ids,
        "market": {
            "last_price": packet.market_snapshot.last_price,
            "change_pct": packet.market_snapshot.change_pct,
            "evidence_ids": packet.market_snapshot.evidence_ids,
        },
        "news_events": [
            {
                "headline": n.headline,
                "sentiment_score": n.sentiment_score,
                "importance_score": n.importance_score,
                "evidence_ids": n.evidence_ids,
            }
            for n in packet.news_events[:5]  # limit to avoid token bloat
        ],
        "filing_risk_flags": [
            flag
            for f in packet.filing_events
            for flag in f.risk_flags
        ],
        "candidate_reason": packet.candidate_reason,
    }
