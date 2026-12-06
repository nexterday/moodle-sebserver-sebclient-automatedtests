"""Builds the self-contained HTML report (one file, no internet needed)."""
from __future__ import annotations

import base64
import html
import json
import re
import time
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import ROOT
from .journey import JOURNEY, SYSTEMS

TEMPLATES = Path(__file__).parent / "templates"
SECRET_RE = re.compile(r"(?i)(password|secret|token|key)(['\"]?\s*[:=]\s*['\"]?)([^\s'\",}]+)")


def redact(text: str) -> str:
    return SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}••••••", text or "")


def _img_data(run_dir: Path, name: str) -> str:
    p = run_dir / name
    if not p.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def _fmt_duration(sec: float) -> str:
    if sec < 1:
        return f"{int(sec * 1000)} ms"
    if sec < 90:
        return f"{sec:.1f} s"
    return f"{int(sec // 60)} min {int(sec % 60)} s"


def build_model(results: dict[str, Any], run_dir: Path, history: list[dict]) -> dict[str, Any]:
    stages_raw = results.get("stages", {})
    stages = []
    for stage in JOURNEY:
        r = stages_raw.get(stage.id, {})
        status = r.get("status", "notrun")
        if status == "notrun" and stage.real_client_only:
            status = "skipped"
            r = {**r, "skip_reason": r.get("skip_reason") or "Needs the real-client runner (docs/06-real-seb-clients.md)."}
        stages.append({
            "id": stage.id,
            "system": stage.system,
            "system_name": SYSTEMS[stage.system],
            "title": stage.title,
            "proves": stage.proves,
            "status": status,
            "duration": _fmt_duration(r.get("duration", 0.0)),
            "evidence": {k: redact(str(v)) for k, v in (r.get("evidence") or {}).items()},
            "steps": r.get("steps", []),
            "error": redact(r.get("error", "")),
            "hint_title": r.get("hint_title", ""),
            "hint_body": r.get("hint_body", ""),
            "skip_reason": r.get("skip_reason", ""),
            "screenshots": [{"name": n, "data": _img_data(run_dir, n)} for n in r.get("screenshots", [])],
            "logs": {k: redact(v) for k, v in (r.get("logs") or {}).items()},
            "real_client_only": stage.real_client_only,
        })

    counts = {k: sum(1 for s in stages if s["status"] == k) for k in ("passed", "failed", "skipped", "notrun")}
    ran = counts["passed"] + counts["failed"]
    first_fail = next((s for s in stages if s["status"] == "failed"), None)

    per_system = []
    for key, name in SYSTEMS.items():
        mine = [s for s in stages if s["system"] == key]
        failed = sum(1 for s in mine if s["status"] == "failed")
        passed = sum(1 for s in mine if s["status"] == "passed")
        skipped = sum(1 for s in mine if s["status"] in ("skipped", "notrun"))
        state = "failed" if failed else ("passed" if passed and not skipped else ("partial" if passed else "skipped"))
        per_system.append({"key": key, "name": name, "failed": failed, "passed": passed,
                           "skipped": skipped, "total": len(mine), "state": state})

    if counts["failed"]:
        verdict, verdict_text = "failed", "Something is broken"
    elif ran == 0:
        verdict, verdict_text = "skipped", "Nothing was run"
    elif counts["skipped"] or counts["notrun"]:
        verdict, verdict_text = "partial", "Everything that ran passed — some stages were skipped"
    else:
        verdict, verdict_text = "passed", "The whole exam journey works"

    started = results.get("started", time.time())
    finished = results.get("finished", started)
    trend = [h for h in history[-12:]]

    return {
        "title": results.get("meta", {}).get("title", "SEB Exam Journey"),
        "meta": {k: redact(str(v)) for k, v in results.get("meta", {}).items() if k not in ("title", "sample")},
        "stages": stages,
        "counts": counts,
        "ran": ran,
        "pass_pct": round(100 * counts["passed"] / ran) if ran else 0,
        "verdict": verdict,
        "verdict_text": verdict_text,
        "first_fail": first_fail,
        "per_system": per_system,
        "started": time.strftime("%A, %d %B %Y, %H:%M", time.localtime(started)),
        "total_duration": _fmt_duration(finished - started),
        "trend": trend,
        "sample": bool(results.get("meta", {}).get("sample")),
    }


def render(results: dict[str, Any], run_dir: Path, history: list[dict] | None = None) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        autoescape=select_autoescape(["html"]),
    )
    env.filters["nl2br"] = lambda s: html.escape(s or "").replace("\n", "<br>")
    model = build_model(results, run_dir, history or [])
    return env.get_template("report.html.j2").render(**model)


def write_report(run_dir: Path, history_file: Path | None = None) -> Path:
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    history: list[dict] = []
    if history_file and history_file.exists():
        history = json.loads(history_file.read_text(encoding="utf-8"))
    out = run_dir / "report.html"
    out.write_text(render(results, run_dir, history), encoding="utf-8")
    model = build_model(results, run_dir, history)
    if history_file is not None:
        history.append({
            "when": results.get("started"),
            "passed": model["counts"]["passed"],
            "failed": model["counts"]["failed"],
            "skipped": model["counts"]["skipped"] + model["counts"]["notrun"],
            "verdict": model["verdict"],
            "run": run_dir.name,
        })
        history_file.write_text(json.dumps(history[-50:], indent=2), encoding="utf-8")
    return out
