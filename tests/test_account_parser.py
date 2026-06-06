"""Tests for account CSV parser."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.schemas import AccountSnapshot, DataMode


def _write_csv(content: str) -> Path:
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    tmp.write(content)
    tmp.flush()
    return Path(tmp.name)


def test_parse_sample_csv():
    from src.account_layer.csv_parser import parse_account_csv
    sample = Path("data/sample_account/sample_margin_account.csv")
    result = parse_account_csv(sample)
    assert isinstance(result, AccountSnapshot)
    assert len(result.positions) == 4
    tickers = {p.ticker for p in result.positions}
    assert "TSLA" in tickers
    assert "NVDA" in tickers


def test_tickers_are_uppercase():
    from src.account_layer.csv_parser import parse_account_csv
    csv = _write_csv("ticker,quantity,market_value\ntsla,10,2000\n")
    result = parse_account_csv(csv)
    assert result.positions[0].ticker == "TSLA"


def test_alias_symbol_column():
    from src.account_layer.csv_parser import parse_account_csv
    csv = _write_csv("symbol,qty,value\nAAPL,5,950\n")
    result = parse_account_csv(csv)
    assert result.positions[0].ticker == "AAPL"
    assert result.positions[0].quantity == 5.0


def test_alias_shares_column():
    from src.account_layer.csv_parser import parse_account_csv
    csv = _write_csv("code,shares,market_value\nMSFT,20,8300\n")
    result = parse_account_csv(csv)
    assert result.positions[0].ticker == "MSFT"


def test_optional_columns_none():
    from src.account_layer.csv_parser import parse_account_csv
    csv = _write_csv("ticker,quantity,market_value\nSPY,10,5400\n")
    result = parse_account_csv(csv)
    pos = result.positions[0]
    assert pos.cost_basis is None
    assert pos.unrealized_pnl is None


def test_returns_account_snapshot_type():
    from src.account_layer.csv_parser import parse_account_csv
    sample = Path("data/sample_account/sample_margin_account.csv")
    result = parse_account_csv(sample)
    assert isinstance(result, AccountSnapshot)
    assert result.data_mode == DataMode.MOCK


def test_missing_csv_raises():
    from src.account_layer.csv_parser import parse_account_csv
    with pytest.raises(FileNotFoundError):
        parse_account_csv("nonexistent_file.csv")


def test_fallback_account_defaults():
    from src.account_layer.csv_parser import parse_account_csv
    csv = _write_csv("ticker,quantity,market_value\nAMZN,1,180\n")
    result = parse_account_csv(csv)
    assert result.buying_power > 0
    assert result.cash > 0
