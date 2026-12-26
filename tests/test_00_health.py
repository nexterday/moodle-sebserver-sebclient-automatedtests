"""Stages S00-S03: are the systems up, installed and talking to each other?"""
import re

import pytest

from sebe2e.clients import ApiError


@pytest.mark.stage("S00")
def test_moodle_reachable(ev, moodle):
    with ev.step("Open Moodle's login page"):
        r = moodle.get("/login/index.php")
    ev.evidence("address", moodle.base)
    ev.evidence("HTTP status", r.status_code)
    assert r.status_code == 200, f"Moodle answered with HTTP {r.status_code}"
    with ev.step("The page looks like Moodle"):
        assert "moodle" in r.text.lower(), "The page does not look like Moodle (no 'moodle' in the HTML)."
    with ev.step("Moodle knows itself under the same address as the test"):
        # Every page carries the wwwroot. Automatic sign-in and the browser exam key fail when it is another address.
        found = re.search(r'"wwwroot":"([^"]+)"', r.text)
        wwwroot = found.group(1).replace("\\/", "/") if found else ""
        ev.evidence("wwwroot", wwwroot or "not found in the page")
        assert not wwwroot or wwwroot == moodle.base, (
            f"wwwroot of Moodle is {wwwroot}, but moodle.url in the settings is {moodle.base}. They must be identical.")


@pytest.mark.stage("S01")
def test_sebserver_reachable(ev, sebserver):
    with ev.step("Open the SEB Server start page"):
        r = sebserver.reachable()
    ev.evidence("address", sebserver.base)
    ev.evidence("HTTP status", r.status_code)
    assert r.status_code < 500, f"SEB Server answered with HTTP {r.status_code}"


@pytest.mark.stage("S02")
def test_moodle_version_and_plugin(ev, moodle, shared):
    with ev.step("Ask Moodle for its version through the web service"):
        release = moodle.release()
    ev.evidence("Moodle release", release)
    assert release.startswith("5."), f"Expected Moodle 5.x but found '{release}'."
    with ev.step("Check the SEB Server plugin functions are registered"):
        functions = moodle.functions()
    needed = {"quizaccess_sebserver_get_exams", "quizaccess_sebserver_set_restriction",
              "quizaccess_sebserver_get_restriction"}
    missing = needed - functions
    ev.evidence("plugin functions found", ", ".join(sorted(f for f in functions if "sebserver" in f)) or "none")
    assert not missing, f"The SEB Server plugin is not (fully) installed. Missing: {', '.join(sorted(missing))}"
    shared["moodle_functions"] = functions


@pytest.mark.stage("S03")
def test_ws_token_works(ev, moodle):
    with ev.step("Call core_webservice_get_site_info with the SEB Server token"):
        try:
            info = moodle.ws("core_webservice_get_site_info")
        except ApiError as exc:
            raise AssertionError(f"Moodle rejected the SEB Server web service token: {exc}") from exc
    ev.evidence("web service user", info.get("username"))
    ev.evidence("site name", info.get("sitename"))
    assert info.get("username"), "The token belongs to no user."
