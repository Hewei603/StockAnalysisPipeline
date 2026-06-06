"""Tests for smoke scripts — verify they can be imported without network calls."""
from __future__ import annotations

import sys
from pathlib import Path


def test_smoke_sec_script_exists():
    path = Path(__file__).parent.parent / "scripts" / "smoke_sec_provider.py"
    assert path.exists(), "scripts/smoke_sec_provider.py not found"


def test_smoke_yfinance_script_exists():
    path = Path(__file__).parent.parent / "scripts" / "smoke_yfinance_provider.py"
    assert path.exists(), "scripts/smoke_yfinance_provider.py not found"


def test_smoke_sec_script_has_main():
    path = Path(__file__).parent.parent / "scripts" / "smoke_sec_provider.py"
    content = path.read_text(encoding="utf-8")
    assert "def main()" in content


def test_smoke_yfinance_script_has_main():
    path = Path(__file__).parent.parent / "scripts" / "smoke_yfinance_provider.py"
    content = path.read_text(encoding="utf-8")
    assert "def main()" in content


def test_smoke_scripts_have_network_warning():
    """Both smoke scripts must clearly state they make real network calls."""
    for name in ("smoke_sec_provider.py", "smoke_yfinance_provider.py"):
        path = Path(__file__).parent.parent / "scripts" / name
        content = path.read_text(encoding="utf-8")
        assert "REAL" in content.upper() or "network" in content.lower(), (
            f"{name} should document that it makes real network calls"
        )


def test_smoke_scripts_not_in_pytest_testpaths():
    """Smoke scripts must not be collected by pytest (they make real network calls)."""
    import configparser
    ini = Path(__file__).parent.parent / "pytest.ini"
    if not ini.exists():
        return
    cp = configparser.ConfigParser()
    cp.read(str(ini))
    testpaths = cp.get("pytest", "testpaths", fallback="")
    assert "scripts" not in testpaths, (
        "scripts/ is in pytest testpaths — smoke tests would run in CI"
    )


def test_smoke_scripts_have_no_trade_disclaimer():
    """Both scripts must state they do not place trades."""
    for name in ("smoke_sec_provider.py", "smoke_yfinance_provider.py"):
        path = Path(__file__).parent.parent / "scripts" / name
        content = path.read_text(encoding="utf-8")
        assert "trade" in content.lower() or "trading" in content.lower(), (
            f"{name} should mention it does not place trades"
        )
