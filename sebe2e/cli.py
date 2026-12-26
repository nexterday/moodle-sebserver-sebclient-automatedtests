"""Command line entry used by run.sh / run.ps1 (inside the runner container).

    python -m sebe2e.cli test [pytest args]   run the journey and build the report
    python -m sebe2e.cli doctor               check settings and reachability, explain problems
    python -m sebe2e.cli discover             try SEB Server API paths and show what works
    python -m sebe2e.cli provision-seb        create the link to Moodle and the exam template in SEB Server
    python -m sebe2e.cli report [run-folder]  rebuild report.html of the newest (or given) run
    python -m sebe2e.cli demo-report          make a SAMPLE report with made-up data
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from . import config as cfgmod
from .journey import JOURNEY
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
    # Every stage that was asked for has to run, except those that need a real SEB client.
    needed = [s.id for s in JOURNEY if not s.real_client_only]
    if args[:1] == ["--until"]:
        needed = needed[:needed.index(args[1]) + 1] if args[1] in needed else needed
    elif args:
        needed = []
    gaps = [i for i in needed if data["stages"].get(i, {}).get("status") != "passed"]
    print(f"\nResult: {p} passed, {f} failed, {k} skipped")
    print(f"Report: {out}")
    print(f"        (also reports/latest.html)")
    if gaps and not f:
        print(f"NOT COMPLETE: {', '.join(gaps)} did not run. The report names the reasons.")
    return 1 if f or gaps else 0


def cmd_doctor(_: list[str]) -> int:
    import requests
    import urllib3

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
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
            # The certificate of the built-in Moodle is home-made.
            r = requests.get(url, timeout=10, verify=False)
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
    candidates = ["/admin-api/v1/lms-setup", "/admin-api/v1/exam", "/admin-api/v1/exam-template",
                  "/admin-api/v1/institution", "/admin-api/v1/useraccount", "/admin-api/v1/client_configuration",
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
    """Creates the link to Moodle (Assessment Tool), an SEB configuration and the exam template in SEB Server."""
    from .clients import ApiError, Moodle, SebServer

    s = cfgmod.load()
    api = SebServer(s)
    prov = Moodle(s).provision
    name = s.get("sebserver.assessment_tool_name")
    template = s.get("sebserver.exam_template_name")
    try:
        institution = api.entries("institution")[0]["id"]
        tool = api.find_by_name("lms_setup", name)
        if not tool:
            tool = api.create("lms_setup", {
                "institutionId": institution, "name": name, "lmsType": "MOODLE_PLUGIN", "lmsUrl": Moodle(s).api_base,
                "lmsRestApiToken": prov["webservice"]["token"],
                "lmsClientname": prov["webservice"]["username"], "lmsClientsecret": prov["webservice"]["password"]})
            print(f"Created Assessment Tool '{name}'.")
        # Only a tested setup can be switched on.
        errors = api.get(f"{api.paths['lms_setup']}/test/{tool['id']}").get("errors", [])
        if errors:
            raise ApiError("SEB Server cannot use the web services of Moodle: "
                           + "; ".join(f"{e.get('errorType')} {e.get('errorMessage')}" for e in errors))
        if not tool.get("active"):
            api.create(f"{api.paths['lms_setup']}/{tool['id']}/active", {})
        print(f"Assessment Tool '{name}' is connected and active.")
        if not api.find_by_name("exam_template", template):
            config = f"{template} configuration"
            node = api.find_by_name("configuration", config) or api.create("configuration", {
                "institutionId": institution, "name": config, "type": "TEMPLATE", "templateId": 0,
                "status": "READY_TO_USE", "owner": s.get("sebserver.admin_user")})
            api.create("exam_template", {
                "institutionId": institution, "name": template, "examType": "MANAGED", "configurationTemplateId": node["id"],
                "supporter": s.get("sebserver.admin_user"), "institutionalDefault": "true", "lmsIntegration": "true"})
        print(f"Exam template '{template}' is ready.")
        return 0
    except ApiError as exc:
        print(f"The automatic setup of SEB Server stopped: {exc}\n"
              "Other versions of SEB Server may need other values. You can do it by hand in about 5 minutes,\n"
              "see 'If the link or the template is missing' in docs/01-quickstart.md. Values to type:\n"
              f"  Name: {name}\n  Type: Moodle with SEB Server plugin\n  URL: {Moodle(s).api_base}\n"
              f"  User, password and token: {s.get('moodle.state_file')}\n  Exam template: {template}")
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
