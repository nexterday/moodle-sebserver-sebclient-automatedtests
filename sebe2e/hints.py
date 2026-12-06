"""Turns an error text into a plain-language explanation."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from .config import ROOT


def load_hints(path: Path | None = None) -> list[dict]:
    p = path or ROOT / "config" / "hints.yaml"
    if not p.exists():
        return []
    return yaml.safe_load(p.read_text(encoding="utf-8")) or []


def find_hint(stage_id: str, error: str, hints: list[dict] | None = None) -> tuple[str, str]:
    for h in hints if hints is not None else load_hints():
        pattern = h.get("match")
        if pattern and error and re.search(pattern, error, re.IGNORECASE):
            return h.get("title", ""), (h.get("body") or "").strip()
        if h.get("stage") == stage_id:
            return h.get("title", ""), (h.get("body") or "").strip()
    return "", ""
