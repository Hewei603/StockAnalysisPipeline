"""Tests that packaging files exist."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_pyproject_toml_exists():
    assert (ROOT / "pyproject.toml").exists()


def test_pyproject_toml_valid():
    import tomllib
    with open(ROOT / "pyproject.toml", "rb") as f:
        data = tomllib.load(f)
    assert data["project"]["name"] == "cyborg-quant-pipeline"
    assert "1.0.0" in data["project"]["version"]
    # Check entry point
    scripts = data["project"]["scripts"]
    assert "cyborg-quant" in scripts


def test_license_exists():
    assert (ROOT / "LICENSE").exists()
    content = (ROOT / "LICENSE").read_text()
    assert "MIT" in content


def test_changelog_exists():
    assert (ROOT / "CHANGELOG.md").exists()
    content = (ROOT / "CHANGELOG.md").read_text()
    assert "1.0.0-rc1" in content


def test_contributing_exists():
    assert (ROOT / "CONTRIBUTING.md").exists()


def test_security_md_exists():
    assert (ROOT / "SECURITY.md").exists()


def test_disclaimer_exists():
    assert (ROOT / "DISCLAIMER.md").exists()
    content = (ROOT / "DISCLAIMER.md").read_text()
    assert "financial advice" in content.lower()


def test_requirements_files_exist():
    assert (ROOT / "requirements.txt").exists()
    assert (ROOT / "requirements-dev.txt").exists()
    assert (ROOT / "requirements-llm.txt").exists()
    assert (ROOT / "requirements-notify.txt").exists()


def test_docker_files_exist():
    assert (ROOT / "Dockerfile").exists()
    assert (ROOT / "docker-compose.yml").exists()
    assert (ROOT / ".dockerignore").exists()


def test_readme_en_exists():
    assert (ROOT / "README_EN.md").exists()


def test_config_yaml_exists():
    assert (ROOT / "config" / "default.yaml").exists()
    assert (ROOT / "config" / "local.example.yaml").exists()
