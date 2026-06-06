# Returns current UTC datetime. Can be overridden via FIXED_NOW env var for testing.
import os
from datetime import datetime, timezone


def now_utc() -> datetime:
    fixed = os.environ.get("FIXED_NOW") or os.environ.get("RUN_DATE")
    if fixed:
        try:
            if "T" in fixed:
                return datetime.fromisoformat(fixed.replace("Z", "+00:00"))
            else:
                return datetime.strptime(fixed, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return datetime.now(timezone.utc)
