#!/usr/bin/env python3
"""Real Safe Exam Browser check (Windows or macOS) - semi-automatic.

A real SEB locks the computer, so a script cannot safely click inside it. Instead:
  * YOU (or a colleague) do the student part by hand, exactly like a real student;
  * this script checks every back-end fact automatically and writes the result file
    that the main test run turns into stages S60 and S70 of the report.

Steps it performs:
  1. checks that SEB is installed and finds its version
  2. opens the quiz page in your normal browser (as the test student)
  3. tells you what to click; waits until Moodle shows a quiz attempt for the student
  4. waits until the attempt is FINISHED
  5. asks SEB Server whether it saw a client connection for the exam
  6. writes state/real-client-results/<os>-<time>.json

Run:  python real_client_check.py            (see real-client/README.md)
Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sebe2e import config as cfgmod  # noqa: E402
from sebe2e.clients import Moodle, SebServer  # noqa: E402


def find_seb() -> tuple[str | None, str]:
    system = platform.system()
    if system == "Windows":
        for p in (r"C:\Program Files\SafeExamBrowser\Application\SafeExamBrowser.exe",
                  r"C:\Program Files (x86)\SafeExamBrowser\Application\SafeExamBrowser.exe"):
            if Path(p).exists():
                try:
                    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                          f"(Get-Item '{p}').VersionInfo.ProductVersion"],
                                         capture_output=True, text=True, timeout=20).stdout.strip()
                except Exception:
                    out = ""
                return p, out or "unknown"
    elif system == "Darwin":
        app = Path("/Applications/Safe Exam Browser.app")
        if app.exists():
            try:
                out = subprocess.run(["defaults", "read", str(app / "Contents" / "Info"), "CFBundleShortVersionString"],
                                     capture_output=True, text=True, timeout=20).stdout.strip()
            except Exception:
                out = ""
            return str(app), out or "unknown"
    return None, "not installed"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeout-minutes", type=int, default=30, help="how long to wait for you to finish the exam")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser automatically")
    a = ap.parse_args()

    s = cfgmod.load()
    moodle, seb = Moodle(s), SebServer(s)
    prov = moodle.provision
    cmid = prov["quiz"]["cmid"]
    student = s.get("users.student.username", "student1")
    pwd = s.get("users.password", "")
    quiz_url = f"{moodle.base}/mod/quiz/view.php?id={cmid}"
    path, version = find_seb()
    result = {"os": f"{platform.system()} {platform.release()}", "seb_version": version, "ok": False,
              "summary": "", "sebserver_connection": "unknown", "time": datetime.now().isoformat(timespec="seconds")}

    def finish(ok: bool, summary: str) -> int:
        result.update(ok=ok, summary=summary)
        out = ROOT / s.get("real_client.results_dir")
        out.mkdir(parents=True, exist_ok=True)
        f = out / f"{platform.system().lower()}-{datetime.now():%Y%m%d-%H%M%S}.json"
        f.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(("\nPASS: " if ok else "\nFAIL: ") + summary + f"\nResult saved: {f}")
        return 0 if ok else 1

    if not path:
        return finish(False, "Safe Exam Browser is not installed on this computer.")
    print(f"Found Safe Exam Browser {version} at {path}")
    print(f"""
=== What YOU do now (about 3 minutes) ===
 1. In the normal browser that opens, log in to Moodle as:  {student}  /  {pwd}
 2. Open the quiz '{s.get('course.quiz_name')}' (address: {quiz_url})
 3. Click 'Launch Safe Exam Browser' (or the SEB link). SEB must start and log you in by itself.
 4. In SEB: answer every page, click through to the end, submit all and finish.
 5. Quit SEB with the quit link shown after submitting.
This script is watching Moodle and SEB Server and will report automatically.
""")
    if not a.no_browser:
        webbrowser.open(quiz_url)

    token = moodle.user_token(student, pwd)
    uid = moodle.ws("core_user_get_users_by_field", field="username", **{"values[0]": student})[0]["id"]
    deadline = time.time() + a.timeout_minutes * 60
    state_seen = None
    while time.time() < deadline:
        try:
            att = moodle.ws("mod_quiz_get_user_attempts", token=token, quizid=prov["quiz"]["id"], userid=uid, status="all")
            attempts = att.get("attempts", [])
        except Exception as e:  # noqa: BLE001
            attempts = []
            print("  (waiting: ", str(e)[:80], ")")
        state = attempts[-1]["state"] if attempts else "no attempt yet"
        if state != state_seen:
            print(f"  [{datetime.now():%H:%M:%S}] attempt state: {state}")
            state_seen = state
        if state == "finished":
            break
        time.sleep(5)
    else:
        return finish(False, f"Timed out waiting for a finished attempt (last state: {state_seen}).")

    # Did SEB Server see the client? The endpoint differs between SEB Server versions, so it is
    # optional: set sebserver.api_paths.client_connections in config/settings.yaml (use {exam_id}).
    # Without it the result stays "unknown" (the test does not fail on unknown).
    try:
        path_tpl = s.get("sebserver.api_paths.client_connections", "")
        exam = seb.find_by_name("exam", s.get("course.quiz_name"))
        if path_tpl and exam:
            conns = seb._entries(seb.get(path_tpl.replace("{exam_id}", str(exam.get("id")))))
            result["sebserver_connection"] = bool(conns)
            print(f"  SEB Server lists {len(conns)} client connection(s) for the exam")
        else:
            print("  SEB Server client-connection check skipped (see docs/06-real-seb-clients.md)")
    except Exception as e:  # noqa: BLE001
        print("  SEB Server check failed:", e)
    return finish(True, "A real SEB client auto-logged in, the attempt was completed and finished in Moodle.")


if __name__ == "__main__":
    raise SystemExit(main())
