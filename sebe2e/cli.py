"""Command line entry used by run.sh / run.ps1 (inside the runner container).

    python -m sebe2e.cli test [pytest args]   run the journey and build the report
    python -m sebe2e.cli doctor               check settings and reachability, explain problems
    python -m sebe2e.cli discover             try SEB Server API paths and show what works
    python -m sebe2e.cli provision-seb        create the Moodle link + template in SEB Server (best effort)
    python -m sebe2e.cli report [run-folder]  rebuild report.html of the newest (or given) run
    python -m sebe2e.cli demo-report          make a SAMPLE report with made-up data
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from . import config as cfgmod
from .report import write_report


def _runs(base: Path) -> list[Path]:
    return sorted([p for p in base.glob("run-*") if p.is_dir()])


def cmd_test(args: list[str]) -> int:
    import pytest

    settings = cfgmod.load()
    base = cfgmod.ROOT / settings.get("report.dir", "reports")
    base.mkdir(exist_ok=True)
    before = set(_runs(base))
    code = pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "-rN",
                        str(cfgmod.ROOT / "tests"), *args])
    new = [p for p in _runs(base) if p not in before]
    if not new:
        print("No run folder was created - see the messages above.")
        return int(code) or 1
    run = new[-1]
    if not (run / "results.json").exists():
        print("The run ended before results were written.")
        return int(code) or 1
    out = write_report(run, base / "history.json")
    shutil.copyfile(out, base / "latest.html")
    for old in _runs(base)[: -int(settings.get("report.keep_runs", 20))]:
        shutil.rmtree(old, ignore_errors=True)
    data = json.loads((run / "results.json").read_text(encoding="utf-8"))
    stages = data["stages"].values()
    p = sum(1 for s in stages if s["status"] == "passed")
    f = sum(1 for s in stages if s["status"] == "failed")
    k = sum(1 for s in stages if s["status"] in ("skipped", "notrun"))
    print(f"\nResult: {p} passed, {f} failed, {k} skipped")
    print(f"Report: {out}")
    print(f"        (also reports/latest.html)")
    return 1 if f else 0


def cmd_doctor(_: list[str]) -> int:
    import requests

    problems = 0

    def line(ok: bool, text: str, fix: str = "") -> None:
        nonlocal problems
        print(("  OK    " if ok else "  FAIL  ") + text)
        if not ok:
            problems += 1
            if fix:
                print("        -> " + fix)

    print("Checking your setup...\n")
    try:
        s = cfgmod.load()
        line(True, f"settings file {s.source.name} is readable")
    except cfgmod.ConfigError as exc:
        line(False, "settings file", str(exc))
        return 1
    for name, url, fix in (
        ("Moodle", s.get("moodle.url"), "Run './run.sh status'; first start takes 5-10 minutes. Check PUBLIC_HOST/MOODLE_PORT in .env."),
        ("SEB Server", s.get("sebserver.url"), "Run './run.sh status'; check SEBSERVER_PORT in .env and './run.sh logs sebserver'."),
    ):
        try:
            r = requests.get(url, timeout=10)
            line(r.status_code < 500, f"{name} answers at {url} (HTTP {r.status_code})", fix)
        except Exception as exc:  # noqa: BLE001
            line(False, f"{name} is not reachable at {url}: {type(exc).__name__}", fix)
    state = cfgmod.ROOT / s.get("moodle.state_file")
    line(state.exists(), "Moodle provisioning file exists", "Wait until Moodle is 'healthy', or run './run.sh provision'.")
    if shutil.which("docker"):
        line(True, "docker is available (inside runner: not needed)")
    print("\nAll good - run './run.sh test'." if not problems else f"\n{problems} problem(s). Fix the first one, then run doctor again.")
    return 1 if problems else 0


def cmd_discover(_: list[str]) -> int:
    from .clients import ApiError, SebServer

    s = cfgmod.load()
    api = SebServer(s)
    print(f"SEB Server: {api.base}")
    try:
        api.token()
        print("  OK    login (token) works")
    except Exception as exc:  # noqa: BLE001
        print(f"  FAIL  login: {exc}\n        Check sebserver.api_client_id/secret and admin user/password in settings.yaml.")
        return 1
    candidates = ["/admin-api/v1/info", "/admin-api/v1/lms-setup", "/admin-api/v1/exam", "/admin-api/v1/exam-template",
                  "/admin-api/v1/institution", "/admin-api/v1/user-account", "/admin-api/v1/seb-client-config",
                  "/admin-api/v1/configuration-node", "/admin-api/v1/monitoring"]
    for path in candidates:
        try:
            body = api.get(path)
            n = len(SebServer._entries(body))
            print(f"  OK    GET {path}  ({n} entries)")
        except ApiError as exc:
            print(f"  --    GET {path}  {str(exc)[:80]}")
    print("\nPut working paths into config/settings.yaml under sebserver.api_paths (see docs/03-configuration.md).")
    return 0


def cmd_provision_seb(_: list[str]) -> int:
    """Best effort: creates the Assessment Tool setup. SEB Server's GUI is the reference."""
    import requests

    from .clients import SebServer

    s = cfgmod.load()
    api = SebServer(s)
    try:
        token = api.token()
    except Exception as exc:  # noqa: BLE001
        print(f"Cannot sign in to SEB Server: {exc}")
        return 1
    prov = json.loads((cfgmod.ROOT / s.get("moodle.state_file")).read_text(encoding="utf-8"))
    name = s.get("sebserver.assessment_tool_name")
    if api.find_by_name("lms_setup", name):
        print(f"Assessment Tool '{name}' already exists - nothing to do.")
        return 0
    payload = {
        "name": name, "lmsType": "MOODLE_PLUGIN", "lmsUrl": s.get("moodle.url"),
        "lmsRestApiToken": prov["webservice"]["token"],
        "lmsClientname": prov["webservice"]["username"], "lmsClientsecret": prov["webservice"]["password"],
    }
    r = requests.post(api.base + api.paths["lms_setup"], data=payload, timeout=30,
                      headers={"Authorization": f"Bearer {token}"})
    if r.status_code in (200, 201):
        print(f"Created Assessment Tool '{name}'. Activate it in SEB Server (Assessment Tool Setup -> Activate) if needed.")
        return 0
    print(f"SEB Server did not accept the automatic setup (HTTP {r.status_code}).\n"
          "That is normal if your SEB Server version differs. Do it by hand, it takes 3 minutes:\n"
          "see docs/01-quickstart.md step 6 (Assessment Tool) and step 7 (Exam template).\n"
          f"Values to type:\n  Name: {name}\n  Type: Moodle with SEB Server plugin\n  URL: {s.get('moodle.url')}\n"
          f"  Username: {prov['webservice']['username']}\n  Password: {prov['webservice']['password']}\n  (or Token: {prov['webservice']['token']})")
    return 1


def cmd_report(args: list[str]) -> int:
    s = cfgmod.load()
    base = cfgmod.ROOT / s.get("report.dir", "reports")
    run = Path(args[0]) if args else (_runs(base) or [None])[-1]
    if not run or not (run / "results.json").exists():
        print("No run found. Run './run.sh test' first.")
        return 1
    out = write_report(run, None)
    print(out)
    return 0


def cmd_demo(_: list[str]) -> int:
    from .demo import make_sample

    base = cfgmod.ROOT / "reports"
    for name, kw in (("sample-failed", {"fail_at": "S31"}), ("sample-passed", {"fail_at": None})):
        out = make_sample(base / name, **kw)
        print(out)
    return 0


COMMANDS = {"test": cmd_test, "doctor": cmd_doctor, "discover": cmd_discover, "provision-seb": cmd_provision_seb,
            "report": cmd_report, "demo-report": cmd_demo}


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in COMMANDS:
        print(__doc__)
        return 2
    try:
        return COMMANDS[argv[0]](argv[1:])
    except cfgmod.ConfigError as exc:
        print(f"\nSETTINGS PROBLEM: {exc}")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
