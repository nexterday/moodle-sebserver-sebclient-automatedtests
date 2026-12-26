"""pytest glue: records every stage, takes screenshots and builds hints.

Normal users never edit this file. Test authors only need the ``ev`` fixture:

    @pytest.mark.stage("S42")
    def test_something(ev):
        with ev.step("Open the page"):
            ...
        ev.evidence("some key", "some value")
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pytest

from sebe2e import config as cfgmod
from sebe2e.clients import Moodle, SebServer
from sebe2e.hints import find_hint, load_hints
from sebe2e.journey import BY_ID, JOURNEY, REQUIRES
from sebe2e.results import Recorder


def pytest_addoption(parser):
    parser.addoption("--until", metavar="STAGE", help="run the journey only up to this stage, for example S42")


def pytest_collection_modifyitems(config, items):
    last = config.getoption("--until")
    if not last:
        return
    # A stage builds on those before it, so none of them can be left out.
    order = {stage.id: number for number, stage in enumerate(JOURNEY)}
    if last not in order:
        raise pytest.UsageError(f"There is no stage {last}. Stages: {', '.join(order)}")

    def wanted(item):
        marker = item.get_closest_marker("stage")
        return bool(marker) and order[marker.args[0]] <= order[last]
    config.hook.pytest_deselected(items=[i for i in items if not wanted(i)])
    items[:] = [i for i in items if wanted(i)]


def pytest_configure(config):
    config.addinivalue_line("markers", "stage(id): which stage of the exam journey this test belongs to")


# ----------------------------------------------------------------------------- session
@pytest.fixture(scope="session")
def settings():
    try:
        return cfgmod.load()
    except cfgmod.ConfigError as exc:
        pytest.exit(str(exc), returncode=3)


@pytest.fixture(scope="session")
def recorder(settings):
    base = cfgmod.ROOT / settings.get("report.dir", "reports")
    run_dir = base / ("run-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    run_dir.mkdir(parents=True, exist_ok=True)
    rec = Recorder(run_dir, {
        "title": settings.get("title", "SEB Exam Journey"),
        "Moodle": settings.get("moodle.url"),
        "SEB Server": settings.get("sebserver.url"),
        "SEB client": "simulated (Playwright/Chromium)" if settings.get("seb_simulation.enabled", True) else "off",
        "Runner": "sebe2e " + __import__("sebe2e").__version__,
    })
    pytest._sebe2e_recorder = rec  # used by the cli to write the report afterwards
    yield rec
    rec.write()


@pytest.fixture(scope="session")
def moodle(settings):
    return Moodle(settings)


@pytest.fixture(scope="session")
def sebserver(settings):
    return SebServer(settings)


@pytest.fixture(scope="session")
def ms(settings):
    return int(settings.get("timeouts.ui_seconds", 30)) * 1000


@pytest.fixture(scope="session")
def pw_browser(settings):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=settings.get("browser.headless", True),
            slow_mo=settings.get("browser.slow_mo_ms", 0),
            args=["--no-sandbox"],
        )
        yield browser
        browser.close()


# Values that later stages need from earlier ones are kept here.
@pytest.fixture(scope="session")
def shared():
    return {}


# ----------------------------------------------------------------------------- evidence
class Evidence:
    def __init__(self, stage):
        self._stage = stage
        self._pages = []

    @contextmanager
    def step(self, text):
        entry = {"text": text, "status": "passed"}
        self._stage.steps.append(entry)
        try:
            yield
        except BaseException:
            entry["status"] = "failed"
            raise

    def evidence(self, key, value):
        self._stage.evidence[key] = value

    def log(self, name, text):
        self._stage.logs[name] = text

    def watch(self, page):
        """Pages registered here get a screenshot when the test fails."""
        self._pages.append(page)
        return page


@pytest.fixture
def ev(request, recorder):
    marker = request.node.get_closest_marker("stage")
    stage_id = marker.args[0] if marker else "S??"
    request.node._stage_id = stage_id
    return Evidence(recorder.stage(stage_id))


# ----------------------------------------------------------------------------- hooks
def pytest_runtest_setup(item):
    marker = item.get_closest_marker("stage")
    if not marker:
        return
    stage_id = marker.args[0]
    rec = getattr(pytest, "_sebe2e_recorder", None)
    if rec is None:
        return
    for needed in REQUIRES.get(stage_id, []):
        st = rec.stages.get(needed)
        if st and st.status in ("failed", "skipped"):
            what = "failed" if st.status == "failed" else "was skipped"
            reason = f"Skipped because {needed} ({BY_ID[needed].title}) {what}."
            rec.stage(stage_id).skip_reason = reason
            pytest.skip(reason)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    marker = item.get_closest_marker("stage")
    rec = getattr(pytest, "_sebe2e_recorder", None)
    if not marker or rec is None or report.when not in ("setup", "call"):
        return
    stage_id = marker.args[0]
    st = rec.stage(stage_id)
    if item.nodeid not in st.test_ids:
        st.test_ids.append(item.nodeid)

    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        status = {"passed": "passed", "failed": "failed", "skipped": "skipped"}[report.outcome]
        rec.merge_outcome(stage_id, status, getattr(report, "duration", 0.0))

    if report.failed:
        text = report.longreprtext
        st.error = (st.error + "\n\n" if st.error else "") + text[-3500:]
        st.hint_title, st.hint_body = find_hint(stage_id, text, load_hints())
        funcargs = getattr(item, "funcargs", {})
        evobj = funcargs.get("ev")
        for i, page in enumerate(getattr(evobj, "_pages", [])):
            try:
                name = f"{stage_id}-{i + 1}.png"
                page.screenshot(path=str(rec.run_dir / name), full_page=True)
                st.screenshots.append(name)
            except Exception:
                pass
        _attach_docker_logs(st)
    elif report.skipped and not st.skip_reason:
        st.skip_reason = str(report.longrepr[-1]) if report.longrepr else "skipped"


def _attach_docker_logs(st):
    """Best effort: the runner container has no docker CLI, so logs come from run.sh (see logs/)."""
    logs_dir = cfgmod.ROOT / "reports" / "service-logs"
    for name in ("moodle", "sebserver"):
        f = logs_dir / f"{name}.log"
        if f.exists():
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()[-60:]
            st.logs[f"{name} (last 60 lines)"] = "\n".join(lines)
