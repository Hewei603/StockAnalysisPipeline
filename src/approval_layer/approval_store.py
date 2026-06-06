"""In-memory + optional file store for approval tokens."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.approval_layer.approval_token import ApprovalToken


class ApprovalStore:
    def __init__(self, store_path: Optional[Path] = None) -> None:
        self._tokens: dict[str, ApprovalToken] = {}
        self._store_path = store_path

    def save(self, token: ApprovalToken) -> None:
        self._tokens[token.token_id] = token
        if self._store_path:
            self._persist()

    def get(self, token_id: str) -> Optional[ApprovalToken]:
        return self._tokens.get(token_id)

    def all(self) -> list[ApprovalToken]:
        return list(self._tokens.values())

    def _persist(self) -> None:
        if not self._store_path:
            return
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        data = {k: v.model_dump(mode="json") for k, v in self._tokens.items()}
        self._store_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def load_from_file(self) -> None:
        if not self._store_path or not self._store_path.exists():
            return
        try:
            data = json.loads(self._store_path.read_text(encoding="utf-8"))
            for tid, tdata in data.items():
                self._tokens[tid] = ApprovalToken.model_validate(tdata)
        except Exception:
            pass
