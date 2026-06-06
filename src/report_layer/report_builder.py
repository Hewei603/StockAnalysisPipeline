"""Daily report builder — generates Chinese Markdown report."""
from __future__ import annotations

from pathlib import Path

from src.config import config
from src.schemas import SCHEMA_VERSION, DailyRunResult, DataMode, TradeAction


def build_report(result: DailyRunResult, output_dir: Path) -> Path:
    """Write daily_report.md to output_dir and return the path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "daily_report.md"

    lines: list[str] = []
    rm = result.run_metadata
    is_replay = rm.replay_mode if rm else False

    # ── Title ────────────────────────────────────────────────────────────────
    title_suffix = "【回放模式】" if is_replay else ""
    lines += [
        f"# Cyborg Quant Pipeline — 每日研究报告 {title_suffix}",
        "",
        f"**运行ID**: `{result.run_id}`",
        f"**生成时间**: {result.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"**数据模式**: {result.data_mode.value}",
        f"**Schema版本**: {result.schema_version}",
        "",
        "> ⚠️ **免责声明**: 本报告不是投资建议。MVP 阶段禁用真实交易。"
        " MOCK 或 DEGRADED 数据不会触发真实下单。",
        "",
    ]

    # ── 回放模式说明 ─────────────────────────────────────────────────────────
    if is_replay and rm:
        lines += [
            "## 回放模式",
            "",
            "> 本报告由历史运行结果重新生成，**未调用任何数据提供商**。",
            "> 所有数据来自已保存的 DailyRunResult 快照。",
            "",
            f"- 原始运行ID: `{rm.replayed_from_run_id}`",
            f"- 回放时间: {rm.replayed_at.strftime('%Y-%m-%d %H:%M:%S UTC') if rm.replayed_at else 'N/A'}",
            "- 所有计划 executable=false（回放模式强制）",
            "",
        ]

    # ── 运行元数据 ────────────────────────────────────────────────────────────
    if rm:
        lines += [
            "## 运行元数据",
            "",
            "| 参数 | 值 |",
            "|------|-----|",
            f"| schema_version | {rm.schema_version} |",
            f"| app_env | {rm.app_env} |",
            f"| report_only | {rm.report_only} |",
            f"| live_trading_enabled | {rm.live_trading_enabled} |",
            f"| paper_trading_enabled | {rm.paper_trading_enabled} |",
            f"| data_mode | {rm.data_mode.value} |",
            f"| provider_names | {', '.join(rm.provider_names)} |",
            f"| replay_mode | {rm.replay_mode} |",
            "",
        ]

    # ── 真实数据开关状态 ──────────────────────────────────────────────────────
    if not is_replay:
        lines += [
            "## 数据源开关状态",
            "",
            "| 开关 | 状态 |",
            "|------|------|",
            f"| REAL_DATA_ENABLED | {'✅ 开启' if config.REAL_DATA_ENABLED else '❌ 关闭（默认离线MOCK模式）'} |",
            f"| SEC_PROVIDER_ENABLED | {'✅ 开启' if config.SEC_PROVIDER_ENABLED else '❌ 关闭'} |",
            f"| YFINANCE_PROVIDER_ENABLED | {'✅ 开启' if config.YFINANCE_PROVIDER_ENABLED else '❌ 关闭'} |",
            "",
        ]
        if not config.REAL_DATA_ENABLED:
            lines += [
                "> **注意**: 所有数据来自确定性 MOCK 数据源。",
                "> 如需真实数据，请设置 `REAL_DATA_ENABLED=true` 并配置相应提供商。",
                "",
            ]

    # ── Provider health ───────────────────────────────────────────────────────
    if result.provider_health:
        lines += ["## 数据提供商健康状态", ""]
        for ph in result.provider_health:
            status_icon = "✅" if ph.status == "ok" else "⚠️"
            lines.append(
                f"- {status_icon} **{ph.provider_name}** ({ph.provider_type}) "
                f"— 状态: {ph.status}, 数据模式: {ph.data_mode.value}, "
                f"股票数: {len(ph.tickers_served)}"
            )
            if ph.error_message:
                lines.append(f"  - 错误: {ph.error_message}")
        lines.append("")

    # ── 证据链摘要 ────────────────────────────────────────────────────────────
    lines += ["## 证据链摘要", ""]
    if result.evidence_manifest_path:
        lines.append(f"- 证据清单路径: `{result.evidence_manifest_path}`")
    # Count evidence items from packets
    all_evd_ids: set[str] = set()
    source_types: set[str] = set()
    data_modes: set[str] = set()
    for pkt in result.research_packets:
        all_evd_ids.update(pkt.evidence_ids)
        data_modes.add(pkt.data_mode.value)
    for sig in result.debate_signals:
        all_evd_ids.update(sig.evidence_ids)
    # Collect source types from provider health
    for ph in result.provider_health:
        source_types.add(ph.provider_type)
    lines += [
        f"- 证据条目数量: {len(all_evd_ids)}",
        f"- 数据来源类型: {', '.join(sorted(source_types)) if source_types else '无'}",
        f"- 数据模式: {', '.join(sorted(data_modes)) if data_modes else '无'}",
        f"- 提供商健康概要: {', '.join(ph.status for ph in result.provider_health)}",
        "",
    ]

    # ── 缓存审计摘要 ──────────────────────────────────────────────────────────
    lines += ["## 缓存审计摘要", ""]
    if result.cache_manifest_path:
        lines.append(f"- 缓存清单路径: `{result.cache_manifest_path}`")
    lines += [
        "- 缓存命中数: 0（MOCK模式无文件缓存）" if not config.REAL_DATA_ENABLED else "- 见缓存清单文件",
        "",
    ]

    # ── 数据质量摘要 ─────────────────────────────────────────────────────────
    if result.research_packets:
        lines += ["## 数据质量摘要", ""]
        lines.append("| 股票 | 数据质量分 | 数据模式 | 证据数 |")
        lines.append("|------|-----------|---------|--------|")
        for pkt in result.research_packets:
            lines.append(
                f"| {pkt.ticker} | {pkt.data_quality_score:.2f} | "
                f"{pkt.data_mode.value} | {len(pkt.evidence_ids)} |"
            )
        lines.append("")
        lines += [
            "> 数据质量分说明: 1.0=最高质量(实时数据+新闻+申报), ",
            "> MOCK数据基础分约0.50, DEGRADED数据最低约0.10。",
            "",
        ]

    # ── 账户概览 ─────────────────────────────────────────────────────────────
    acc = result.account_snapshot
    lines += [
        "## 账户概览",
        "",
        f"| 项目 | 数值 |",
        f"|------|------|",
        f"| 账户总值 | ${acc.account_value:,.0f} |",
        f"| 现金 | ${acc.cash:,.0f} |",
        f"| 购买力 | ${acc.buying_power:,.0f} |",
        f"| 保证金已用 | ${acc.margin_used:,.0f} |",
        f"| 保证金使用率 | {acc.margin_used / acc.account_value:.1%} |",
        "",
    ]

    # ── 当前持仓摘要 ─────────────────────────────────────────────────────────
    lines += ["## 当前持仓摘要", ""]
    if acc.positions:
        lines.append("| 股票 | 数量 | 市值 | 成本 | 浮盈/亏 | 浮盈% |")
        lines.append("|------|------|------|------|---------|-------|")
        for p in acc.positions:
            cost = f"${p.cost_basis:,.2f}" if p.cost_basis is not None else "—"
            pnl = f"${p.unrealized_pnl:,.2f}" if p.unrealized_pnl is not None else "—"
            pnl_pct = f"{p.unrealized_pnl_pct:.2f}%" if p.unrealized_pnl_pct is not None else "—"
            lines.append(
                f"| {p.ticker} | {p.quantity:.0f} | ${p.market_value:,.2f} "
                f"| {cost} | {pnl} | {pnl_pct} |"
            )
        lines.append("")
    else:
        lines += ["_无持仓数据_", ""]

    # ── 候选股票宇宙 ─────────────────────────────────────────────────────────
    lines += ["## 明日重点关注股票", ""]
    analyzed = [c for c in result.candidates if c.should_analyze]
    for c in analyzed:
        held_tag = "已持仓" if c.already_held else "观察"
        lines.append(f"- **{c.ticker}** ({held_tag}) — {c.reason}，事件分 {c.event_score:.2f}")
    lines.append("")

    # ── 个股 AI 辩论摘要 ─────────────────────────────────────────────────────
    lines += ["## 个股 AI 辩论摘要", ""]

    signal_map = {s.ticker: s for s in result.debate_signals}
    plan_map = {p.ticker: p for p in result.risk_plans}
    packet_map = {pkt.ticker: pkt for pkt in result.research_packets}

    for ticker in [c.ticker for c in analyzed]:
        signal = signal_map.get(ticker)
        plan = plan_map.get(ticker)
        pkt = packet_map.get(ticker)
        if signal is None:
            continue

        lines += [f"### {ticker}", ""]

        # Evidence reference
        if signal.evidence_ids:
            evd_short = ", ".join(signal.evidence_ids[:3])
            if len(signal.evidence_ids) > 3:
                evd_short += f" ... 共{len(signal.evidence_ids)}条"
            lines += [f"**证据编号**: {evd_short}", ""]

        lines += ["**多头理由**", ""]
        for b in signal.bull_case:
            lines.append(f"- {b}")
        lines.append("")

        lines += ["**空头理由**", ""]
        for b in signal.bear_case:
            lines.append(f"- {b}")
        lines.append("")

        lines += [
            f"**AI 原始建议**: {signal.action.value} | "
            f"置信度: {signal.confidence:.0%} | "
            f"原始金额: ${signal.raw_ai_notional:,.0f}",
            "",
        ]

        if plan:
            lines += [
                f"**风控后建议**: {plan.final_action.value} | "
                f"风控金额: ${plan.risk_adjusted_notional:,.0f}",
                "",
            ]
            if plan.risk_warnings:
                lines += ["**风控警告**", ""]
                for w in plan.risk_warnings:
                    lines.append(f"- ⚠️ {w}")
                lines.append("")
            if plan.hard_blocks:
                lines += ["**硬性拦截原因**", ""]
                for hb in plan.hard_blocks:
                    lines.append(f"- 🚫 {hb}")
                lines.append("")

        lines += ["**辩论日志**", ""]
        for rd in signal.debate_log:
            lines += [
                f"> **第 {rd.round_index} 轮**",
                f"> 多头: {rd.bull_argument}",
                f"> 空头: {rd.bear_argument}",
                f"> 裁判: {rd.judge_comment}",
                "",
            ]

    # ── 明日人工操作剧本 ─────────────────────────────────────────────────────
    lines += ["## 明日人工操作剧本", ""]
    has_action = False
    for plan in result.risk_plans:
        if plan.final_action not in (TradeAction.HOLD, TradeAction.NO_TRADE, TradeAction.WATCH):
            lines.append(
                f"- **{plan.ticker}**: 建议 {plan.final_action.value}，"
                f"金额 ${plan.risk_adjusted_notional:,.0f}"
                f"（需人工确认，executable={plan.executable}）"
            )
            has_action = True
    if not has_action:
        lines.append("本次无主动操作建议。所有持仓维持观察。")
    lines.append("")

    # ── Disclaimer ───────────────────────────────────────────────────────────
    lines += [
        "---",
        "",
        "## 风险声明",
        "",
        "- **本报告不是投资建议。**",
        "- **MVP 阶段禁用真实交易。**",
        "- **MOCK 或 DEGRADED 数据不会触发真实下单。**",
        "- 所有分析基于模拟数据，不代表真实市场状况。",
        "- 投资有风险，入市需谨慎。",
        "",
    ]

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
