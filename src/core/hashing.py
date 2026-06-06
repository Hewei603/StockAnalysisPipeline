import hashlib
import json


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def sha256_short(data: str | bytes) -> str:
    return sha256_hex(data)[:8]


def hash_dict(d: dict) -> str:
    return sha256_hex(json.dumps(d, sort_keys=True, ensure_ascii=False))
