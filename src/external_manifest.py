"""External repository integrity manifest.

Computes and stores SHA256 hashes of all files under external/ repos.
Used to verify that external/ dirs remain unmodified between runs.

Rules:
- Skips files larger than MAX_FILE_BYTES (10 MB)
- Skips: .git/, node_modules/, __pycache__/, .venv/, dist/, build/
- Output JSON is written to data/manifests/external_manifest.json
- Safe to call even if external repos are absent
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).parent.parent.parent
_MANIFEST_DIR = _ROOT / "data" / "manifests"
_EXTERNAL_DIR = _ROOT / "external"

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB

_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "dist", "build"}


def _sha256_file(path: Path) -> Optional[str]:
    """Return hex SHA256 of file, or None if file is too large or unreadable."""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        h = hashlib.sha256()
        with path.open("rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _scan_repo(repo_dir: Path) -> dict[str, str]:
    """Return {relative_path_str: sha256_hex} for all scannable files."""
    result: dict[str, str] = {}
    if not repo_dir.is_dir():
        return result
    for path in sorted(repo_dir.rglob("*")):
        if not path.is_file():
            continue
        # Skip blacklisted directories anywhere in the path
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(repo_dir).as_posix()
        digest = _sha256_file(path)
        if digest is not None:
            result[rel] = digest
    return result


def build_external_manifest(output_path: Optional[Path] = None) -> Path:
    """Scan all external repos, build manifest JSON, write to disk, return path."""
    if output_path is None:
        output_path = _MANIFEST_DIR / "external_manifest.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    repos: dict[str, dict] = {}
    if _EXTERNAL_DIR.is_dir():
        for repo_dir in sorted(_EXTERNAL_DIR.iterdir()):
            if repo_dir.is_dir() and repo_dir.name not in _SKIP_DIRS:
                file_hashes = _scan_repo(repo_dir)
                repos[repo_dir.name] = {
                    "path": repo_dir.as_posix(),
                    "file_count": len(file_hashes),
                    "files": file_hashes,
                }

    manifest = {
        "schema_version": "0.2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "external_dir": _EXTERNAL_DIR.as_posix(),
        "repos": repos,
    }
    output_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return output_path


def verify_manifest(manifest_path: Path) -> dict[str, bool]:
    """Re-scan external repos and compare to stored manifest.

    Returns {repo_name: True} if unchanged, {repo_name: False} if modified.
    A repo absent from both the manifest and disk is treated as True (no change).
    """
    if not manifest_path.exists():
        return {}
    try:
        stored = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}

    results: dict[str, bool] = {}
    for repo_name, repo_data in stored.get("repos", {}).items():
        repo_dir = _EXTERNAL_DIR / repo_name
        current = _scan_repo(repo_dir)
        stored_files = repo_data.get("files", {})
        results[repo_name] = current == stored_files
    return results
