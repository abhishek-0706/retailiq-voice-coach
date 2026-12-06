"""Local demo storage with atomic writes and immutable practice snapshots."""
import hashlib
import json
import re
from pathlib import Path
from uuid import uuid4

from . import config

FACTS_DIR = config.DATA_DIR / "facts"
SESSIONS_DIR = config.DATA_DIR / "sessions"
for directory in (FACTS_DIR, SESSIONS_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def _safe(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,120}", name):
        raise ValueError("Invalid identifier")
    return name


def _write(path: Path, value: dict) -> None:
    temp = path.with_suffix(f".{uuid4().hex}.tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def flyer_path(product_id: str) -> Path | None:
    pid = _safe(product_id)
    for directory in (config.FLYER_DIR, config.SAMPLE_FLYER_DIR):
        for ext in (".pdf", ".png", ".jpg", ".jpeg"):
            p = directory / f"{pid}{ext}"
            if p.is_file():
                return p
    return None


def all_flyers() -> list[Path]:
    found = {}
    for directory in (config.SAMPLE_FLYER_DIR, config.FLYER_DIR):
        for p in sorted(directory.iterdir()):
            if p.is_file() and p.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg"):
                found[p.stem] = p
    return list(found.values())


def revision(pack: dict) -> str:
    return hashlib.sha256(json.dumps(pack, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def save_pack(product_id: str, pack: dict, usage: dict | None = None, approved: bool = False) -> dict:
    pid = _safe(product_id)
    rec = {"product_id": pid, "approved": approved, "pack": pack,
           "revision": revision(pack), "ingest_usage": usage or {}}
    source = flyer_path(pid)
    if source:
        rec["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    _write(FACTS_DIR / f"{pid}.json", rec)
    return rec


def load_pack(product_id: str) -> dict | None:
    p = FACTS_DIR / f"{_safe(product_id)}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save_session(session: dict) -> str:
    sid = _safe(session.get("session_id") or f"s{uuid4().hex}")
    session["session_id"] = sid
    _write(SESSIONS_DIR / f"{sid}.json", session)
    return sid


def seed_samples() -> None:
    """Ship fictional examples, never prior conversations or approvals."""
    for p in (config.ROOT / "examples" / "fact_packs").glob("*.json"):
        rec = json.loads(p.read_text(encoding="utf-8"))
        if not load_pack(rec["product_id"]):
            save_pack(rec["product_id"], rec["pack"], approved=False)
