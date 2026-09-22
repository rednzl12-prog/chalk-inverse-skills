from __future__ import annotations
import json, re, hashlib
from datetime import datetime, timezone

ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
DECK_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def slug(value: str, max_len: int = 80) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "-", str(value)).strip("-").lower()
    return (value or "item")[:max_len]

def stable_id(prefix: str, value: str, max_len: int = 80) -> str:
    base = slug(value, max_len=max_len-9)
    digest = hashlib.sha1(str(value).encode("utf-8")).hexdigest()[:8]
    return f"{prefix}-{base}-{digest}"[:max_len]

def load_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)

def dump_json(value, path):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
