"""Main pipeline orchestrator for Cyborg-Quant-Pipeline."""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.account_layer.csv_parser import parse_account_csv
from src.audit_layer.logger import (
    log_candidates,
    log_run_end,
    log_run_start,
    log_ticker_error,
    log_ticker_result,
    setup_logger,
)
from src.config import config, get_now
from src.data_layer.cache_manifest import build_cache_manifest, write_cache_manifest
from src.data_layer.data_quality import compute_data_quality
from src.data_layer.provider_registry import build_provider_bundle
from src.discovery_layer.candidate_builder import build_candidates
from src.evidence_layer.evidence_store import EvidenceStore
from src.external_manifest import build_external_manifest
from src.notify_layer.card_builder import build_card_payload
from src.reasoning_layer.mock_debate_adapter import MockDebateAdapter
from src.report_layer.report_builder import build_report
from src.risk_layer.risk_engine import apply_risk
from src.schemas import (
    AIDebateSignal,
    CandidateTicker,
    DailyRunResult,
    DataMode,
    ProviderHealthReport,
    RiskAdjustedTradePlan,
    RunMetadata,
    SCHEMA_VERSION,
    SourceTrust,
    TickerResearchPacket,
)


def run_pipeline(csv_path: str) -> DailyRunResult:
    """Execute the full daily research pipeline and return a DailyRunResult."""

    run_start_time = time.monotonic()
    generated_at = get_now()
    run_id = f"run-{generated_at.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    today_str = generated_at.strftime("%Y-%m-%d")

    root = Path(__file__).parent.parent
    log_dir = root / "data" / "logs"
    output_dir = root / "data" / "outputs" / today_str / run_id

    logger = setup_logger(run_id, log_dir)
    log_run_start(logger, run_id, config.as_safe_dict(), csv_path)

    # ── 1. Parse account ─────────────────────────────────────────────────────
    account = parse_account_csv(csv_path)
    logger.info(
        "Account parsed: %d positions, account_value=$%.0f",
        len(account.positions), account.account_value,
    )

    # ── 2. Build provider bundle ─────────────────────────────────────────────
    tickers_watchlist = list(config.WATCHLIST)
    bundle = build_provider_bundle(tickers_watchlist)

    # ── 3. Build candidate universe ──────────────────────────────────────────
    from src.data_layer.mock_provider import MockDataProvider
    mock_for_candidates = MockDataProvider()
    candidates: list[CandidateTicker] = build_candidates(account, mock_for_candidates)
    log_candidates(logger, candidates)

    analyzed = [c for c in candidates if c.should_analyze]

    # ── 4. Initialize evidence store ─────────────────────────────────────────
    evidence_store = EvidenceStore(run_id, generated_at)

    # ── 5. Per-ticker: data → research packet → debate → risk ────────────────
    position_map = {p.ticker: p for p in account.positions}
    research_packets: list[TickerResearchPacket] = []
    debate_signals: list[AIDebateSignal] = []
    risk_plans: list[RiskAdjustedTradePlan] = []
    provider_errors: list[str] = []

    debate_adapter = MockDebateAdapter()
    overall_data_mode = DataMode.MOCK
    provider_health_status = bundle.health[0].status if bundle.health else "ok"

    for candidate in analyzed:
        ticker = candidate.ticker
        try:
            market = bundle.price_provider.get_market_snapshot(ticker)
            news = bundle.news_social_provider.get_news_events(ticker)
            social = bundle.news_social_provider.get_social_events(ticker)
            filings = bundle.filing_provider.get_filing_events(ticker)

            # Track overall data mode
            if market.data_mode == DataMode.LIVE:
                overall_data_mode = DataMode.LIVE
            elif market.data_mode == DataMode.CACHED and overall_data_mode == DataMode.MOCK:
                overall_data_mode = DataMode.CACHED

            # Register evidence
            market_evd_id = evidence_store.register_market(
                ticker, market,
                provider_name=type(bundle.price_provider).__name__,
                health_status=provider_health_status,
            )
            news_evd_ids = evidence_store.register_news(
                ticker, news,
                provider_name=type(bundle.news_social_provider).__name__,
                health_status=provider_health_status,
            )
            social_evd_ids = evidence_store.register_social(
                ticker, social,
                provider_name=type(bundle.news_social_provider).__name__,
                health_status=provider_health_status,
            )
            filing_evd_ids = evidence_store.register_filings(
                ticker, filings,
                provider_name=type(bundle.filing_provider).__name__,
                health_status=provider_health_status,
            )

            all_evd_ids = [market_evd_id] + news_evd_ids + social_evd_ids + filing_evd_ids

            # Attach evidence IDs to sub-objects
            market = market.model_copy(update={"evidence_ids": [market_evd_id]})
            news = [
                n.model_copy(update={"evidence_ids": [eid]})
                for n, eid in zip(news, news_evd_ids)
            ]
            social = [
                s.model_copy(update={"evidence_ids": [eid]})
                for s, eid in zip(social, social_evd_ids)
            ]
            filings = [
                f.model_copy(update={"evidence_ids": [eid]})
                for f, eid in zip(filings, filing_evd_ids)
            ]

            # Determine source trust for this ticker
            ticker_trust = SourceTrust.MOCK_ONLY
            if market.data_mode == DataMode.LIVE:
                ticker_trust = SourceTrust.RESEARCH_ONLY  # yfinance = RESEARCH_ONLY
            elif market.data_mode == DataMode.CACHED:
                ticker_trust = SourceTrust.RESEARCH_ONLY

            dq = compute_data_quality(
                market, news, social, filings,
                evidence_count=len(all_evd_ids),
                stale_cache=False,
                source_trust=ticker_trust,
            )

            packet = TickerResearchPacket(
                ticker=ticker,
                account_position=position_map.get(ticker),
                market_snapshot=market,
                news_events=news,
                social_events=social,
                filing_events=filings,
                candidate_reason=candidate.reason,
                data_quality_score=dq,
                data_mode=market.data_mode,
                evidence_ids=all_evd_ids,
            )
            research_packets.append(packet)

            signal = debate_adapter.analyze(packet)
            debate_signals.append(signal)

            plan = apply_risk(
                signal, account, position_map.get(ticker),
                stale_cache=False,
                source_trust=ticker_trust,
                packet=packet,
            )
            risk_plans.append(plan)

            log_ticker_result(logger, ticker, signal.action.value, plan.final_action.value)

        except Exception as exc:
            log_ticker_error(logger, ticker, exc)
            provider_errors.append(f"{ticker}: {exc}")

    # ── 6. Provider health summary ───────────────────────────────────────────
    provider_health = bundle.health
    if provider_errors and provider_health:
        first = provider_health[0]
        if first.status == "ok":
            updated = first.model_copy(update={
                "status": "degraded",
                "error_message": "; ".join(provider_errors),
            })
            provider_health = [updated] + provider_health[1:]

    # ── 7. Cache manifest ────────────────────────────────────────────────────
    cache_entries = []  # real providers would populate this
    cache_manifest_obj = build_cache_manifest(run_id, generated_at, cache_entries)

    # ── 8. Run metadata ──────────────────────────────────────────────────────
    run_metadata = RunMetadata(
        schema_version=SCHEMA_VERSION,
        run_id=run_id,
        generated_at=generated_at,
        app_env=config.APP_ENV,
        report_only=config.REPORT_ONLY,
        live_trading_enabled=config.LIVE_TRADING_ENABLED,
        paper_trading_enabled=config.PAPER_TRADING_ENABLED,
        data_mode=overall_data_mode,
        provider_names=bundle.provider_names,
        replay_mode=False,
    )

    # ── 9. External manifest ─────────────────────────────────────────────────
    manifest_dir = root / "data" / "manifests"
    try:
        manifest_path = build_external_manifest(manifest_dir / "external_manifest.json")
        external_manifest_path: Optional[str] = str(manifest_path)
    except Exception as exc:
        logger.warning("Could not build external manifest: %s", exc)
        external_manifest_path = None

    # ── 10. Build output files ───────────────────────────────────────────────
    evidence_manifest_path_obj = evidence_store.write(output_dir)
    evidence_manifest_path: Optional[str] = str(evidence_manifest_path_obj)

    cache_manifest_path_obj = write_cache_manifest(cache_manifest_obj, output_dir)
    cache_manifest_path: Optional[str] = str(cache_manifest_path_obj)

    _partial = DailyRunResult(
        run_id=run_id,
        generated_at=generated_at,
        run_metadata=run_metadata,
        account_snapshot=account,
        candidates=candidates,
        research_packets=research_packets,
        debate_signals=debate_signals,
        risk_plans=risk_plans,
        provider_health=provider_health,
        report_markdown_path="",
        card_payload_path="",
        data_mode=overall_data_mode,
        external_manifest_path=external_manifest_path,
        evidence_manifest_path=evidence_manifest_path,
        cache_manifest_path=cache_manifest_path,
    )

    report_path = build_report(_partial, output_dir)
    card_path = build_card_payload(
        _partial.model_copy(update={"report_markdown_path": str(report_path)}),
        output_dir,
    )

    # ── 11. Dashboard ────────────────────────────────────────────────────────
    dashboard_path: Optional[str] = None
    try:
        from src.dashboard_layer.static_dashboard import generate_dashboard
        _for_dashboard = _partial.model_copy(update={
            "report_markdown_path": str(report_path),
            "card_payload_path": str(card_path),
        })
        dp = generate_dashboard(_for_dashboard, output_dir)
        dashboard_path = str(dp)
    except Exception as exc:
        logger.warning("Dashboard generation failed: %s", exc)

    # ── 12. Decision journal ─────────────────────────────────────────────────
    decision_journal_path: Optional[str] = None
    try:
        from src.backtest_layer.decision_journal import write_decision_journal
        _for_journal = _partial.model_copy(update={
            "report_markdown_path": str(report_path),
            "card_payload_path": str(card_path),
        })
        djp = write_decision_journal(_for_journal, output_dir)
        decision_journal_path = str(djp)
    except Exception as exc:
        logger.warning("Decision journal failed: %s", exc)

    result = _partial.model_copy(update={
        "report_markdown_path": str(report_path),
        "card_payload_path": str(card_path),
        "dashboard_path": dashboard_path,
        "decision_journal_path": decision_journal_path,
    })

    # ── 13. Metrics and health ───────────────────────────────────────────────
    metrics_path: Optional[str] = None
    health_path: Optional[str] = None
    try:
        from src.observability_layer.metrics import collect_metrics, write_metrics
        from src.observability_layer.health import collect_health, write_health
        run_duration = time.monotonic() - run_start_time
        metrics = collect_metrics(result, run_duration_seconds=run_duration)
        mp = write_metrics(metrics, output_dir)
        metrics_path = str(mp)
        health = collect_health(result)
        hp = write_health(health, output_dir)
        health_path = str(hp)
    except Exception as exc:
        logger.warning("Metrics/health generation failed: %s", exc)

    result = result.model_copy(update={
        "metrics_path": metrics_path,
        "health_path": health_path,
    })

    # ── 14. Write daily_run_result.json ──────────────────────────────────────
    result_json_path = output_dir / "daily_run_result.json"
    result_json_path.write_text(
        result.model_dump_json(indent=2),
        encoding="utf-8",
    )

    log_run_end(logger, run_id, str(report_path), str(card_path), str(result_json_path))

    # ── 15. Print run summary ─────────────────────────────────────────────────
    try:
        from src.observability_layer.run_summary import print_run_summary
        print_run_summary(result)
    except Exception:
        pass

    return result


def run_replay(source_json_path: str) -> DailyRunResult:
    """Replay mode: regenerate report/card from a saved DailyRunResult.

    Does NOT call any data providers. Regenerates report and card into a new
    output folder, preserving all original data and adding replay metadata.
    """
    source_path = Path(source_json_path)
    if not source_path.exists():
        raise FileNotFoundError(f"Replay source not found: {source_json_path}")

    original_data = json.loads(source_path.read_text(encoding="utf-8"))
    original = DailyRunResult.model_validate(original_data)

    replayed_at = get_now()
    replay_run_id = f"replay-{replayed_at.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    today_str = replayed_at.strftime("%Y-%m-%d")

    root = Path(__file__).parent.parent
    log_dir = root / "data" / "logs"
    output_dir = root / "data" / "outputs" / today_str / replay_run_id

    logger = setup_logger(replay_run_id, log_dir)
    logger.info("Replay mode: loading from %s", source_json_path)

    original_rm = original.run_metadata
    replay_metadata = RunMetadata(
        schema_version=SCHEMA_VERSION,
        run_id=replay_run_id,
        generated_at=replayed_at,
        app_env=original_rm.app_env if original_rm else config.APP_ENV,
        report_only=True,
        live_trading_enabled=False,
        paper_trading_enabled=False,
        data_mode=original.data_mode,
        provider_names=original_rm.provider_names if original_rm else ["REPLAY"],
        replay_mode=True,
        replayed_from_run_id=original.run_id,
        replayed_at=replayed_at,
    )

    safe_plans = [
        p.model_copy(update={"executable": False})
        for p in original.risk_plans
    ]

    replay_result_partial = original.model_copy(update={
        "schema_version": SCHEMA_VERSION,
        "run_id": replay_run_id,
        "generated_at": replayed_at,
        "run_metadata": replay_metadata,
        "risk_plans": safe_plans,
        "report_markdown_path": "",
        "card_payload_path": "",
        "dashboard_path": None,
        "metrics_path": None,
        "health_path": None,
        "decision_journal_path": None,
    })

    report_path = build_report(replay_result_partial, output_dir)
    card_path = build_card_payload(
        replay_result_partial.model_copy(update={"report_markdown_path": str(report_path)}),
        output_dir,
    )

    # Dashboard for replay
    dashboard_path: Optional[str] = None
    try:
        from src.dashboard_layer.static_dashboard import generate_dashboard
        _for_dash = replay_result_partial.model_copy(update={
            "report_markdown_path": str(report_path),
            "card_payload_path": str(card_path),
        })
        dp = generate_dashboard(_for_dash, output_dir)
        dashboard_path = str(dp)
    except Exception as exc:
        logger.warning("Replay dashboard failed: %s", exc)

    # Decision journal for replay
    decision_journal_path: Optional[str] = None
    try:
        from src.backtest_layer.decision_journal import write_decision_journal
        _for_journal = replay_result_partial.model_copy(update={
            "report_markdown_path": str(report_path),
            "card_payload_path": str(card_path),
        })
        djp = write_decision_journal(_for_journal, output_dir)
        decision_journal_path = str(djp)
    except Exception as exc:
        logger.warning("Replay decision journal failed: %s", exc)

    replay_result = replay_result_partial.model_copy(update={
        "report_markdown_path": str(report_path),
        "card_payload_path": str(card_path),
        "dashboard_path": dashboard_path,
        "decision_journal_path": decision_journal_path,
    })

    result_json_path = output_dir / "daily_run_result.json"
    result_json_path.write_text(
        replay_result.model_dump_json(indent=2),
        encoding="utf-8",
    )

    logger.info("Replay complete: %s", replay_run_id)
    return replay_result
