"""Static dashboard generator for Cyborg-Quant-Pipeline.

Generates a single-file static HTML dashboard (no external CDN, works offline).
"""
from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.dashboard_layer.assets import DASHBOARD_CSS, DASHBOARD_JS
from src.schemas import DailyRunResult


def _h(text: str) -> str:
    """HTML-escape a string."""
    return html.escape(str(text), quote=True)


def _badge(text: str, kind: str = "mock") -> str:
    return f'<span class="badge badge-{kind}">{_h(text)}</span>'


def _action_badge(action: str) -> str:
    return f'<span class="badge action-badge">{_h(action)}</span>'


def generate_dashboard(result: DailyRunResult, output_dir: Path) -> Path:
    """Generate dashboard.html in output_dir and return its path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    dashboard_path = output_dir / "dashboard.html"

    rm = result.run_metadata
    is_replay = rm.replay_mode if rm else False
    data_mode = result.data_mode.value

    lines: list[str] = []

    def w(s: str) -> None:
        lines.append(s)

    w("<!DOCTYPE html>")
    w('<html lang="zh-CN">')
    w("<head>")
    w('<meta charset="UTF-8">')
    w('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
    w(f"<title>Cyborg-Quant-Pipeline — {_h(result.run_id)}</title>")
    w(f"<style>{DASHBOARD_CSS}</style>")
    w("</head>")
    w("<body>")

    # Warning banner
    w('<div class="warning-banner">')
    w("&#9888; Live trading disabled. This is a research/report pipeline only. Not financial advice.")
    w("</div>")

    w('<div class="container">')
    w(f"<h1>Cyborg-Quant-Pipeline Dashboard</h1>")

    if is_replay:
        w(_badge("REPLAY MODE", "replay"))

    w(_badge(data_mode, "mock" if data_mode == "MOCK" else "ok"))
    w("<br><br>")

    # Run metadata
    w("<h2>Run Metadata</h2>")
    w('<table class="meta-table">')
    w("<tr><th>Field</th><th>Value</th></tr>")
    w(f"<tr><td>Run ID</td><td>{_h(result.run_id)}</td></tr>")
    w(f"<tr><td>Schema Version</td><td>{_h(result.schema_version)}</td></tr>")
    w(f"<tr><td>Generated At</td><td>{_h(str(result.generated_at))}</td></tr>")
    w(f"<tr><td>Data Mode</td><td>{_h(data_mode)}</td></tr>")
    if rm:
        w(f"<tr><td>App Env</td><td>{_h(rm.app_env)}</td></tr>")
        w(f"<tr><td>Providers</td><td>{_h(', '.join(rm.provider_names))}</td></tr>")
        w(f"<tr><td>Replay Mode</td><td>{_h(str(rm.replay_mode))}</td></tr>")
        if rm.replayed_from_run_id:
            w(f"<tr><td>Replayed From</td><td>{_h(rm.replayed_from_run_id)}</td></tr>")
    w("</table>")

    # Account summary
    acc = result.account_snapshot
    w("<h2>Account Summary</h2>")
    w('<table class="meta-table">')
    w("<tr><th>Field</th><th>Value</th></tr>")
    w(f"<tr><td>Account ID</td><td>{_h(acc.account_id)}</td></tr>")
    w(f"<tr><td>Account Value</td><td>${acc.account_value:,.0f}</td></tr>")
    w(f"<tr><td>Cash</td><td>${acc.cash:,.0f}</td></tr>")
    w(f"<tr><td>Buying Power</td><td>${acc.buying_power:,.0f}</td></tr>")
    w(f"<tr><td>Margin Used</td><td>${acc.margin_used:,.0f}</td></tr>")
    w(f"<tr><td>Positions</td><td>{len(acc.positions)}</td></tr>")
    w("</table>")

    # Provider health
    if result.provider_health:
        w("<h2>Provider Health</h2>")
        w('<table class="summary-table">')
        w("<tr><th>Provider</th><th>Type</th><th>Status</th><th>Tickers</th><th>Cache Hit</th></tr>")
        for ph in result.provider_health:
            status_class = "ok" if ph.status == "ok" else "error"
            w(f"<tr><td>{_h(ph.provider_name)}</td><td>{_h(ph.provider_type)}</td>"
              f"<td>{_badge(ph.status, status_class)}</td>"
              f"<td>{_h(', '.join(ph.tickers_served))}</td>"
              f"<td>{'Yes' if ph.cache_hit else 'No'}</td></tr>")
        w("</table>")

    # Candidates
    w("<h2>Candidate Universe</h2>")
    w('<table class="summary-table">')
    w("<tr><th>Ticker</th><th>Reason</th><th>Event Score</th><th>Liquidity</th><th>Held</th><th>Analyze</th></tr>")
    for c in result.candidates:
        w(f"<tr><td><b>{_h(c.ticker)}</b></td><td>{_h(c.reason)}</td>"
          f"<td>{c.event_score:.2f}</td><td>{c.liquidity_score:.2f}</td>"
          f"<td>{'Yes' if c.already_held else 'No'}</td>"
          f"<td>{'Yes' if c.should_analyze else 'No'}</td></tr>")
    w("</table>")

    # Per-ticker cards
    w("<h2>Per-Ticker Analysis</h2>")
    plan_map = {p.ticker: p for p in result.risk_plans}
    signal_map = {s.ticker: s for s in result.debate_signals}

    for packet in result.research_packets:
        ticker = packet.ticker
        plan = plan_map.get(ticker)
        signal = signal_map.get(ticker)

        w('<div class="ticker-card">')
        w(f"<h3>{_h(ticker)}</h3>")

        # Data quality
        dq = packet.data_quality_score
        dq_class = "ok" if dq >= 0.7 else ("warn" if dq >= 0.4 else "error")
        w(f"Data Quality: {_badge(f'{dq:.2f}', dq_class)} | Data Mode: {_badge(packet.data_mode.value, 'mock')}")

        # Market snapshot
        ms = packet.market_snapshot
        w(f"<br>Last Price: <b>${ms.last_price:.2f}</b>")
        if ms.change_pct is not None:
            pct_class = "ok" if ms.change_pct >= 0 else "error"
            w(f" | Change: {_badge(f'{ms.change_pct:+.2f}%', pct_class)}")

        # Evidence IDs
        w(f"<br><span class='evidence-ids'>Evidence IDs: {_h(', '.join(packet.evidence_ids[:8]))}")
        if len(packet.evidence_ids) > 8:
            w(f" ... (+{len(packet.evidence_ids)-8} more)")
        w("</span>")

        # AI signal
        if signal:
            w(f"<br>AI Signal: {_action_badge(signal.action.value)} confidence={signal.confidence:.0%}")

        # Risk plan
        if plan:
            w(f"<br>Risk Decision: {_action_badge(plan.final_action.value)} notional=${plan.risk_adjusted_notional:.0f}")
            if plan.hard_blocks:
                w(f"<br><span class='block-list'>Hard Blocks: {_h(' | '.join(plan.hard_blocks))}</span>")
            if plan.risk_warnings:
                w(f"<br><span class='warn-list'>Warnings: {_h(' | '.join(plan.risk_warnings[:3]))}")
                if len(plan.risk_warnings) > 3:
                    w(f" (+{len(plan.risk_warnings)-3} more)")
                w("</span>")

        # News
        if packet.news_events:
            w("<br><b>News:</b> <ul>")
            for n in packet.news_events[:3]:
                sentiment = "ok" if n.sentiment_score > 0.2 else ("error" if n.sentiment_score < -0.2 else "warn")
                w(f"<li>{_h(n.headline)} {_badge(f'{n.sentiment_score:+.2f}', sentiment)}</li>")
            w("</ul>")

        w("</div>")

    # Cache summary
    w("<h2>Data Summary</h2>")
    w(f"<p>Research Packets: {len(result.research_packets)} | "
      f"Debate Signals: {len(result.debate_signals)} | "
      f"Risk Plans: {len(result.risk_plans)}</p>")

    if result.evidence_manifest_path:
        w(f"<p>Evidence Manifest: <code>{_h(result.evidence_manifest_path)}</code></p>")
    if result.cache_manifest_path:
        w(f"<p>Cache Manifest: <code>{_h(result.cache_manifest_path)}</code></p>")

    w('<div class="footer">')
    w(f"Generated by Cyborg-Quant-Pipeline v1.0.0-rc1 &mdash; {_h(str(result.generated_at))}<br>")
    w("Not financial advice. All plans have executable=false. Live trading is disabled.")
    w("</div>")

    w("</div>")  # container
    w(f"<script>{DASHBOARD_JS}</script>")
    w("</body>")
    w("</html>")

    dashboard_path.write_text("\n".join(lines), encoding="utf-8")
    return dashboard_path
