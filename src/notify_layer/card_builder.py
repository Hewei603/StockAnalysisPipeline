"""Notification card payload builder.

Generates a JSON payload compatible with Feishu/WeChat/OpenClaw-style cards.
Does NOT send any network requests.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.schemas import SCHEMA_VERSION, DailyRunResult


def build_card_payload(result: DailyRunResult, output_dir: Path) -> Path:
    """Write card_payload.json to output_dir and return the path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    card_path = output_dir / "card_payload.json"

    signal_map = {s.ticker: s for s in result.debate_signals}
    plan_map = {p.ticker: p for p in result.risk_plans}
    packet_map = {pkt.ticker: pkt for pkt in result.research_packets}

    analyzed = [c.ticker for c in result.candidates if c.should_analyze]
    rm = result.run_metadata
    is_replay = rm.replay_mode if rm else False

    cards = []
    for ticker in analyzed:
        signal = signal_map.get(ticker)
        plan = plan_map.get(ticker)
        if signal is None or plan is None:
            continue

        pkt = packet_map.get(ticker)
        dq_score = round(pkt.data_quality_score, 4) if pkt else None
        market_mode = pkt.market_snapshot.data_mode.value if pkt else "MOCK"
        source_trust_summary = (
            pkt.source_records[0].source_trust.value
            if pkt and pkt.source_records
            else "MOCK_ONLY"
        )

        # Per-card provider health summary
        ph_summary = (
            f"共{len(result.provider_health)}个提供商, "
            f"状态: {', '.join(ph.status for ph in result.provider_health)}"
        )

        disabled_reason = "MVP live trading disabled"
        if is_replay:
            disabled_reason = "REPLAY_MODE_NOT_EXECUTABLE"
        elif plan.hard_blocks:
            disabled_reason = plan.hard_blocks[0]

        # Cache status from plan warnings
        cache_status = "ok"
        if any("STALE" in w or "EXPIRED" in w for w in plan.risk_warnings + plan.hard_blocks):
            cache_status = "stale"

        cards.append({
            "ticker": ticker,
            "ai_action": signal.action.value,
            "risk_action": plan.final_action.value,
            "confidence": round(signal.confidence, 4),
            "bull_reasons": signal.bull_case,
            "bear_reasons": signal.bear_case,
            "risk_warnings": plan.risk_warnings,
            "hard_blocks": plan.hard_blocks,
            "original_notional": round(signal.raw_ai_notional, 2),
            "risk_adjusted_notional": round(plan.risk_adjusted_notional, 2),
            "data_quality_score": dq_score,
            "market_data_mode": market_mode,
            "source_trust_summary": source_trust_summary,
            "execution_disabled_reason": disabled_reason,
            "evidence_ids": signal.evidence_ids[:5],  # first 5 for brevity
            "evidence_count": len(signal.evidence_ids),
            "provider_health_summary": ph_summary,
            "cache_status_summary": cache_status,
            "buttons": [
                {
                    "label": "确认执行",
                    "action": "CONFIRM_EXECUTE",
                    "enabled": False,
                    "reason": disabled_reason,
                },
                {
                    "label": "拒绝操作",
                    "action": "REJECT",
                    "enabled": True,
                },
                {
                    "label": "仅加入观察",
                    "action": "WATCH_ONLY",
                    "enabled": True,
                },
            ],
        })

    acc = result.account_snapshot

    provider_health_list = [
        {
            "provider_name": ph.provider_name,
            "provider_type": ph.provider_type,
            "data_mode": ph.data_mode.value,
            "status": ph.status,
            "tickers_served": ph.tickers_served,
            "error_message": ph.error_message,
            "source_trust": ph.source_trust.value,
            "cache_hit": ph.cache_hit,
        }
        for ph in result.provider_health
    ]

    provider_health_summary = (
        f"共 {len(result.provider_health)} 个数据提供商, "
        f"状态: {', '.join(ph.status for ph in result.provider_health)}"
    )

    payload = {
        "schema_version": result.schema_version,
        "run_id": result.run_id,
        "title": "Cyborg Quant Daily Report",
        "mode": "REPLAY_MODE" if is_replay else "MVP_REPORT_ONLY",
        "live_trading_enabled": False,
        "paper_trading_enabled": False,
        "report_only": True,
        "replay_mode": is_replay,
        "replayed_from_run_id": rm.replayed_from_run_id if (rm and is_replay) else None,
        "generated_at": result.generated_at.isoformat(),
        "data_mode": result.data_mode.value,
        "run_metadata": {
            "schema_version": rm.schema_version if rm else SCHEMA_VERSION,
            "app_env": rm.app_env if rm else "local",
            "report_only": rm.report_only if rm else True,
            "live_trading_enabled": rm.live_trading_enabled if rm else False,
            "paper_trading_enabled": rm.paper_trading_enabled if rm else False,
            "provider_names": rm.provider_names if rm else [],
            "data_mode": rm.data_mode.value if rm else "MOCK",
            "replay_mode": rm.replay_mode if rm else False,
        } if rm else None,
        "provider_health": provider_health_list,
        "provider_health_summary": provider_health_summary,
        "evidence_manifest_path": result.evidence_manifest_path,
        "cache_manifest_path": result.cache_manifest_path,
        "account_summary": {
            "account_value": acc.account_value,
            "cash": acc.cash,
            "buying_power": acc.buying_power,
            "margin_used": acc.margin_used,
            "margin_usage_pct": round(acc.margin_used / acc.account_value, 4)
            if acc.account_value > 0 else 0,
            "position_count": len(acc.positions),
        },
        "summary": (
            f"共分析 {len(cards)} 支股票。"
            f"{'回放模式，' if is_replay else 'MVP模式，'}禁用真实交易。"
            f"数据模式: {result.data_mode.value}。"
            f"所有计划 executable=false。"
        ),
        "cards": cards,
        "disclaimer": (
            "本报告不是投资建议。MVP 阶段禁用真实交易。"
            "MOCK 或 DEGRADED 数据不会触发真实下单。"
        ),
    }

    card_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return card_path
