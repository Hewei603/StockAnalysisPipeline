"""Audit logger — writes structured run logs to data/logs/<run_id>.log."""
from __future__ import annotations

import logging
import sys
from pathlib import Path


def setup_logger(run_id: str, log_dir: Path) -> logging.Logger:
    """Configure and return the run logger."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{run_id}.log"

    logger = logging.getLogger(f"cyborg.{run_id}")
    logger.setLevel(logging.DEBUG)

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    # File handler
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    return logger


def log_run_start(logger: logging.Logger, run_id: str, config_dict: dict, csv_path: str) -> None:
    logger.info("=" * 60)
    logger.info("Run started: %s", run_id)
    logger.info("Account CSV: %s", csv_path)
    logger.info("Config: %s", config_dict)


def log_candidates(logger: logging.Logger, candidates) -> None:
    tickers = [c.ticker for c in candidates if c.should_analyze]
    logger.info("Candidates to analyze (%d): %s", len(tickers), tickers)


def log_ticker_result(logger: logging.Logger, ticker: str, action: str, final_action: str) -> None:
    logger.info("Ticker %s: ai=%s → risk=%s", ticker, action, final_action)


def log_ticker_error(logger: logging.Logger, ticker: str, error: Exception) -> None:
    logger.error("Ticker %s failed: %s", ticker, str(error), exc_info=True)


def log_run_end(
    logger: logging.Logger,
    run_id: str,
    report_path: str,
    card_path: str,
    result_path: str,
) -> None:
    logger.info("=" * 60)
    logger.info("Run complete: %s", run_id)
    logger.info("Report: %s", report_path)
    logger.info("Card payload: %s", card_path)
    logger.info("Run result: %s", result_path)
    logger.info("=" * 60)
