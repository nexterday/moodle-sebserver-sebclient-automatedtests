"""Creates SAMPLE reports with made-up data (``./run.sh demo-report``).

Useful to see what a report looks like before anything is installed, and to
check that the report generator itself works.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .hints import find_hint
from .journey import JOURNEY
from .report import write_report

FAKE_SCREEN = """<html><body style="margin:0;font:15px system-ui;background:#f4f6f8">
<div style="background:#1d3a4e;color:#fff;padding:12px 20px;font-weight:600">Moodle · Analysis I (WiSe 2026/27)</div>
<div style="padding:26px 40px"><h2 style="margin:0 0 14px">Klausur Analysis I – Probeklausur</h2>
<div style="background:#fff;border:1px solid #d9e0e6;border-radius:8px;padding:18px;max-width:640px">
<p style="margin:0 0 10px"><b>Dieses Quiz erfordert den Safe Exam Browser.</b></p>
<p style="margin:0 0 16px;color:#566">Bitte starten Sie den Safe Exam Browser über die Schaltfläche unten.</p>
<span style="background:#0f6b78;color:#fff;padding:9px 14px;border-radius:6px;display:inline-block">Safe Exam Browser starten</span>
<span style="border:1px solid #0f6b78;color:#0f6b78;padding:8px 14px;border-radius:6px;display:inline-block;margin-left:8px">SEB-Konfigurationsdatei herunterladen</span>
</div></div></body></html>"""


def _screenshot(path: Path) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 900, "height": 420})
        pg.set_content(FAKE_SCREEN)
        pg.screenshot(path=str(path))
        b.close()


def make_sample(run_dir: Path, *, fail_at: str | None = "S31", real_client: bool = False) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    shot = "S31-quiz-settings.png"
    _screenshot(run_dir / shot)
    stages: dict = {}
    broken = False
    for st in JOURNEY:
        if st.real_client_only and not real_client:
            stages[st.id] = {"id": st.id, "status": "skipped", "duration": 0,
                             "skip_reason": "Needs the real-client runner (docs/06-real-seb-clients.md)."}
            continue
        if broken:
            stages[st.id] = {"id": st.id, "status": "skipped", "duration": 0,
                             "skip_reason": f"Skipped because {fail_at} failed earlier."}
            continue
        r = {"id": st.id, "status": "passed", "duration": 0.4 + (hash(st.id) % 70) / 10,
             "steps": [{"text": "Opened the page", "status": "passed"}, {"text": "Checked the expected result", "status": "passed"}],
             "evidence": {}}
        if st.id == "S02":
            r["evidence"] = {"Moodle release": "5.0.2 (Build: 20250728)", "SEB Server plugin": "quizaccess_sebserver 2025081200"}
        if st.id == "S42":
            r["evidence"] = {"start URL": "https://moodle.example.test/mod/quiz/accessrule/sebserver/…",
                             "config key": "266717e4780bb742c2fbe1939ee1a2188d9347043490d3f58407c7e14d416f5f",
                             "logged in as": "Lena Hoffmann (student1)"}
        if st.id == "S52":
            r["evidence"] = {"pages answered": "5 of 5", "attempt state": "finished", "grade": "8.00 / 10.00"}
        if fail_at == st.id:
            err = ("AssertionError: Exam 'Probeklausur Analysis I' was not found in SEB Server after 60 s.\n"
                   "Looked at: GET /admin-api/v1/exam?name=Probeklausur  ->  200, 0 results")
            title, body = find_hint(st.id, err)
            r.update(status="failed", error=err, hint_title=title, hint_body=body, screenshots=[shot],
                     steps=[{"text": "Teacher opened the quiz settings", "status": "passed"},
                            {"text": "Switched 'Enable SEB Server' to Yes and saved", "status": "passed"},
                            {"text": "Waited up to 60 s for the exam to appear in SEB Server", "status": "failed"}],
                     evidence={"quiz id": "7", "SEB Server exams visible": "0"},
                     logs={"sebserver (last lines)": "WARN  LmsAPITemplate - Failed to get course data for exam import\nERROR RestTemplate - 403 Forbidden on core_course_get_courses"})
            broken = True
        stages[st.id] = r
    results = {"meta": {"title": "SEB Exam Journey", "sample": True, "Moodle": "5.0.2 · http://localhost:8000",
                        "SEB Server": "2.0 · http://localhost:8080", "Runner": "sebe2e 0.1.0",
                        "SEB client": "simulated (Playwright/Chromium)"},
               "started": time.time() - 240, "finished": time.time(), "stages": stages}
    (run_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    hist = run_dir.parent / "history.sample.json"
    hist.write_text(json.dumps([
        {"run": f"run-{i}", "passed": p, "failed": f, "skipped": s, "when": 0}
        for i, (p, f, s) in enumerate([(21, 0, 0), (19, 1, 1), (21, 0, 0), (12, 1, 8), (19, 0, 2), (19, 0, 2), (14, 1, 6)])
    ]), encoding="utf-8")
    return write_report(run_dir, None) if False else _write(run_dir, hist)


def _write(run_dir: Path, hist: Path) -> Path:
    from .report import render

    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    out = run_dir / "report.html"
    out.write_text(render(results, run_dir, json.loads(hist.read_text(encoding="utf-8"))), encoding="utf-8")
    return out
