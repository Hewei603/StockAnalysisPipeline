"""Tests for CLI commands."""
from __future__ import annotations

import subprocess
import sys
import pytest
from pathlib import Path


PYTHON = sys.executable
PROJECT_ROOT = str(Path(__file__).parent.parent)
SAMPLE_CSV = str(Path(PROJECT_ROOT) / "data" / "sample_account" / "sample_margin_account.csv")


def run_cli(*args):
    """Run CLI via subprocess and return (returncode, stdout, stderr)."""
    cmd = [PYTHON, "-m", "src.cli"] + list(args)
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
    )
    return result.returncode, result.stdout, result.stderr


def test_cli_validate_config():
    rc, out, err = run_cli("validate-config")
    assert rc == 0
    assert "Config" in out or "config" in out.lower()


def test_cli_demo_runs():
    rc, out, err = run_cli("demo")
    assert rc == 0
    assert "Cyborg-Quant-Pipeline" in out
    assert "executable=false" in out.lower() or "Run ID" in out


def test_cli_daily_with_csv():
    rc, out, err = run_cli("daily", "--account-csv", SAMPLE_CSV)
    assert rc == 0
    assert "Run ID" in out


def test_cli_inspect_run_invalid_path():
    rc, out, err = run_cli("inspect-run", "/nonexistent/path")
    assert rc != 0


def test_cli_main_no_args():
    """CLI with no args should show help and exit non-zero."""
    rc, out, err = run_cli()
    assert rc != 0 or "usage" in (out + err).lower()


def test_cli_validate_config_function():
    """Test validate-config command via direct function call."""
    from src.cli.app import cmd_validate_config
    import argparse
    args = argparse.Namespace()
    rc = cmd_validate_config(args)
    assert rc == 0


def test_cli_inspect_run_nonexistent(tmp_path):
    """Test inspect-run with a nonexistent path gives nonzero exit."""
    rc, out, err = run_cli("inspect-run", str(tmp_path / "nonexistent.json"))
    assert rc != 0
