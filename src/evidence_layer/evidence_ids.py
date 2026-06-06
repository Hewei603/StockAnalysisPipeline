"""Deterministic evidence ID generation.

Evidence IDs have the format:  EVD-<8-char hex>

The hash is derived from stable, human-meaningful inputs:
  - source_type
  - source_name
  - ticker (if present)
  - timestamp (published_at or fetched_at, truncated to minute for stability)
  - headline/form_type/url (if present)
  - raw_payload_hash (if present)

IDs are deterministic within a run: the same inputs always yield the same ID.
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Optional


def _stable_ts(dt: Optional[datetime]) -> str:
    if dt is None:
        return ""
    # Truncate to minute — avoids sub-second noise while remaining unique enough
    return dt.strftime("%Y%m%dT%H%M")


def make_evidence_id(
    source_type: str,
    source_name: str,
    ticker: Optional[str] = None,
    fetched_at: Optional[datetime] = None,
    published_at: Optional[datetime] = None,
    headline: Optional[str] = None,
    form_type: Optional[str] = None,
    url: Optional[str] = None,
    raw_payload_hash: Optional[str] = None,
) -> str:
    """Return a deterministic EVD-<hex> ID for an evidence item."""
    parts = [
        source_type or "",
        source_name or "",
        (ticker or "").upper(),
        _stable_ts(published_at or fetched_at),
        (headline or "")[:80],
        form_type or "",
        (url or "")[:120],
        raw_payload_hash or "",
    ]
    raw = "|".join(parts).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:8]
    return f"EVD-{digest}"
