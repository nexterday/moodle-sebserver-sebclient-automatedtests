"""Stages S40-S53: what a student (and a teacher/admin) experiences, with a simulated SEB."""
from urllib.parse import urljoin, urlparse

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from sebe2e.clients import SebClient, mask
from sebe2e.sebcrypto import config_key, parse_seb_plist
from sebe2e.simbrowser import new_seb_context
from sebe2e.ui import answer_question, logged_in_user_id, login, sel


def _quiz_url(moodle, shared):
    return f"{moodle.base}/mod/quiz/view.php?id={shared['cmid']}"


def _to_http(url: str, moodle_base: str) -> str:
    """seb:// and sebs:// links are http(s) links with another scheme."""
    p = urlparse(url)
    if p.scheme in ("seb", "sebs"):
        scheme = "https" if p.scheme == "sebs" else "http"
        return url.replace(p.scheme + "://", scheme + "://", 1)
    return urljoin(moodle_base + "/", url)


def _launch_links(page, moodle):
    launch = page.locator(sel("moodle.launch_seb_button")).first
    config = page.locator(sel("moodle.download_config_button")).first
    return (launch.get_attribute("href") if launch.count() else None,
            config.get_attribute("href") if config.count() else None)


def _fetch_config(ctx, link, moodle):
    resp = ctx.request.get(_to_http(link, moodle.base), ignore_https_errors=True)
    assert resp.ok, f"Downloading the SEB configuration failed: HTTP {resp.status} for {link}"
    return parse_seb_plist(resp.body())


@pytest.mark.stage("S40")
def test_student_without_seb_is_blocked(ev, pw_browser, moodle, settings, shared, ms):
    ctx = pw_browser.new_context(ignore_https_errors=True)
    page = ev.watch(ctx.new_page())
    page.set_default_timeout(ms)
    with ev.step("Sign in as the student in a normal browser"):
        login(page, moodle.base, settings.get("users.student.username"), settings.get("users.password"), ms)
    with ev.step("Open the quiz"):
        page.goto(_quiz_url(moodle, shared))
    with ev.step("The attempt button is NOT offered"):
        assert not page.locator(sel("moodle.quiz_start_attempt")).count(), \
            "A normal browser can start the quiz: the SEB lock is not active."
    with ev.step("A way to start SEB is offered"):
        launch, config = _launch_links(page, moodle)
        ev.evidence("launch link", mask(launch or "none"))
        ev.evidence("configuration download link", config or "none")
        assert launch or config, "Neither a 'Start Safe Exam Browser' nor a download button is shown."
    shared["student_ctx"] = ctx


def _open_in_seb(ev, pw_browser, moodle, settings, page, ms, who, wrong_key=False):
    """What SEB does with the launch link on ``page``: returns its browser, its page and its connection to SEB Server."""
    launch, config = _launch_links(page, moodle)
    assert config, f"No SEB download link is available to {who}."
    seb_config = _fetch_config(page.context, config, moodle)
    sim = settings.get("seb_simulation")
    client = None
    if "sebServerURL" in seb_config:
        # The file from Moodle only names SEB Server; the exam and its settings come from there.
        client = SebClient(seb_config, settings.get("timeouts.http_seconds", 20))
        exam = client.connect()
        start = exam["url"]
        client.exam_id = exam["examId"]
        bek = client.browser_exam_key
        seb_config = parse_seb_plist(client.exam_config(exam["examId"]))
    else:
        start, bek = seb_config.get("startURL"), ""
    assert start, "Neither SEB Server nor the SEB configuration names the address of the exam."
    if client:
        client.config = seb_config
    key = config_key(seb_config)
    bek = sim.get("browser_exam_key") or bek
    if wrong_key:
        key, bek = "0" * 64, "0" * 64
    seb_ctx = new_seb_context(pw_browser, sim["user_agent_suffix"], key, bek, mode=sim.get("mode", "both"))
    seb_page = ev.watch(seb_ctx.new_page())
    seb_page.set_default_timeout(ms)
    if launch:
        # The link signs the student in and ends in the download of the file above, so it is no page to wait for.
        seb_ctx.request.get(_to_http(launch, moodle.base))
    seb_page.goto(_to_http(start, moodle.base))
    seb_page.wait_for_load_state("networkidle")
    ev.evidence("exam address", start)
    ev.evidence("config key", key)
    return seb_ctx, seb_page, client


@pytest.mark.stage("S41")
def test_wrong_keys_are_refused(ev, pw_browser, moodle, settings, shared, ms):
    page0 = shared["student_ctx"].new_page()
    page0.goto(_quiz_url(moodle, shared))
    with ev.step("Open the quiz as the student with a deliberately WRONG key"):
        ctx, page, client = _open_in_seb(ev, pw_browser, moodle, settings, page0, ms, "the student", wrong_key=True)
    with ev.step("The student is signed in, but the quiz cannot be started"):
        # Without the sign-in the login page would hide the button too, and the test would prove nothing.
        assert str(logged_in_user_id(page)) == str(shared["uid_student"]), "The student is not signed in."
        page.wait_for_timeout(3000)  # Moodle also checks the keys through JavaScript, and opens the quiz a moment later.
        assert not page.locator(sel("moodle.quiz_start_attempt")).count(), \
            "A client with a wrong SEB key could start the attempt: the key check is not working."
    if client:
        client.quit()
    ctx.close()
    page0.close()


@pytest.mark.stage("S42")
def test_student_autologin(ev, pw_browser, moodle, settings, shared, ms):
    page0 = shared["student_ctx"].new_page()
    page0.goto(_quiz_url(moodle, shared))
    with ev.step("Open the SEB configuration like the SEB client would"):
        seb_ctx, page, client = _open_in_seb(ev, pw_browser, moodle, settings, page0, ms, "the student")
    with ev.step("The student is signed in without typing a password"):
        uid = logged_in_user_id(page)
        ev.evidence("Moodle user id in SEB", uid)
        assert uid, "Nobody is signed in after opening the SEB start URL (automatic login did not work)."
        assert str(uid) == str(shared["uid_student"]), \
            f"Signed in as user {uid}, expected the student {shared['uid_student']}."
    if client:
        with ev.step("Report to SEB Server that the exam has started"):
            client.started(client.exam_id, settings.get("users.student.username"))
    shared["seb_ctx"], shared["seb_page"], shared["seb_client"] = seb_ctx, page, client
    shared["seb_config"] = client.config if client else {}


@pytest.mark.stage("S43")
def test_administrators_not_autologged(ev, pw_browser, moodle, settings, shared, ms):
    ctx = pw_browser.new_context(ignore_https_errors=True)
    page = ev.watch(ctx.new_page())
    page.set_default_timeout(ms)
    with ev.step("Sign in as administrator in a normal browser and open the quiz"):
        login(page, moodle.base, settings.get("moodle.admin_user"), settings.get("moodle.admin_password"), ms)
        page.goto(_quiz_url(moodle, shared))
    launch, config = _launch_links(page, moodle)
    ev.evidence("launch / download link", f"{mask(launch or '-')} / {config or '-'}")
    if not (launch or config):
        ev.evidence("administrator", "no SEB launch link is offered to this role (also fine)")
        ctx.close()
        return
    with ev.step("Open the launch file in a fresh simulated SEB"):
        seb_ctx, seb_page, client = _open_in_seb(ev, pw_browser, moodle, settings, page, ms, "the administrator")
    uid = logged_in_user_id(seb_page)
    ev.evidence("Moodle user id in SEB", uid)
    if client:
        client.quit()
    seb_ctx.close()
    ctx.close()
    assert uid == 0, ("The administrator was signed in automatically. "
                      "A launch link could then give access to the whole site.")


@pytest.mark.stage("S50")
def test_quiz_start_page(ev, moodle, shared):
    page = shared["seb_page"]
    ev.watch(page)
    with ev.step("Open the quiz inside SEB"):
        page.goto(_quiz_url(moodle, shared))
    with ev.step("The attempt button is available"):
        button = page.locator(sel("moodle.quiz_start_attempt")).first
        try:
            # Moodle may check the keys through JavaScript first and load the page again when they are right.
            button.wait_for()
        except PlaywrightTimeout:
            pytest.fail("Inside SEB the quiz does not offer an attempt button.")
        ev.evidence("button", button.inner_text()[:60])


@pytest.mark.stage("S51")
def test_answer_every_page(ev, moodle, settings, shared, ms):
    page = shared["seb_page"]
    ev.watch(page)
    expected_pages = len(settings.get("course.pages"))
    with ev.step("Start the attempt"):
        page.locator(sel("moodle.quiz_start_attempt")).first.click()
        confirm = page.locator(sel("moodle.quiz_start_confirm")).first
        try:
            confirm.wait_for(timeout=3000)
            confirm.click()
        except Exception:
            pass  # no confirmation dialog (no time limit / password)
        page.wait_for_load_state("networkidle")
    answered = types_seen = 0
    kinds = []
    pages_done = 0
    back_tested = False
    with ev.step(f"Answer all pages (expecting {expected_pages})"):
        while pages_done < expected_pages + 3:
            ques = page.locator(".que")
            for i in range(ques.count()):
                kinds.append(answer_question(page, ques.nth(i)))
                answered += 1
            pages_done += 1
            if pages_done == 2 and not back_tested and page.locator(sel("moodle.quiz_previous")).count():
                page.locator(sel("moodle.quiz_previous")).first.click()
                page.wait_for_load_state("networkidle")
                assert page.locator(".que input:checked, .que input[type=text]").count(), \
                    "Going back to the previous page lost the answers."
                page.locator(sel("moodle.quiz_next")).first.click()
                page.wait_for_load_state("networkidle")
                pages_done -= 1          # this page is answered again in the next loop pass
                answered -= ques.count()
                del kinds[-ques.count():]
                back_tested = True
                continue
            nxt = page.locator(sel("moodle.quiz_next")).first
            assert nxt.count(), "No 'Next page' / 'Finish attempt' button on the page."
            nxt.click()
            page.wait_for_load_state("networkidle")
            if "summary.php" in page.url:
                break
    ev.evidence("pages visited", pages_done)
    ev.evidence("questions answered", answered)
    ev.evidence("question types", ", ".join(sorted(set(kinds))))
    assert "summary.php" in page.url, "Never reached the attempt summary page."
    assert pages_done == expected_pages, f"The quiz has {pages_done} pages, expected {expected_pages}."


@pytest.mark.stage("S52")
def test_submit_and_grade(ev, moodle, settings, shared):
    page = shared["seb_page"]
    ev.watch(page)
    with ev.step("Submit all and finish"):
        page.locator(sel("moodle.quiz_submit_all")).first.click()
        page.locator(sel("moodle.quiz_submit_confirm")).first.click()
        page.wait_for_load_state("networkidle")
    with ev.step("The review page shows a finished attempt"):
        assert page.locator(sel("moodle.quiz_summary_finished")).count(), \
            "After submitting, Moodle does not show a finished attempt."
    with ev.step("Moodle's own records agree"):
        token = moodle.user_token(settings.get("users.student.username"), settings.get("users.password"))
        attempts = moodle.ws("mod_quiz_get_user_attempts", token=token, quizid=shared["quiz_id"], status="all")
        states = [a["state"] for a in attempts.get("attempts", [])]
        ev.evidence("attempt states in Moodle", ", ".join(states) or "none")
        assert "finished" in states, "Moodle has no finished attempt for the student."
    shared["finished_page"] = page


@pytest.mark.stage("S53")
def test_quit_link(ev, moodle, settings, shared):
    page = shared["finished_page"]
    ev.watch(page)
    expect = settings.get("seb_simulation.expect_quit_link", True)
    with ev.step("Leave the review and return to the quiz page"):
        page.goto(_quiz_url(moodle, shared))
        page.wait_for_load_state("networkidle")
    link = page.locator(sel("moodle.quit_seb_button")).first
    target = link.get_attribute("href") if link.count() else ""
    quit_url = shared.get("seb_config", {}).get("quitURL", "")
    ev.evidence("quit link", target or "none")
    ev.evidence("quit address in the SEB configuration", quit_url or "none")
    if expect:
        assert target, ("No 'Exit Safe Exam Browser' link after the quiz. Enable the quit button in the quiz settings "
                        "and the quit link in the exam configuration (or set seb_simulation.expect_quit_link: false).")
        # SEB closes only when it is sent to exactly this address.
        assert not quit_url or target.rstrip("/") == quit_url.rstrip("/"), \
            f"The link leads to {target}, but SEB only closes at {quit_url}."


@pytest.mark.stage("S60")
def test_sebserver_saw_client(ev, sebserver, settings, shared):
    client = shared.get("seb_client")
    if not client:
        pytest.skip("The exam did not run through SEB Server, so it knows nothing about the client.")
    token = client.headers["SEBConnectionToken"]

    def entry():
        found = [e for e in sebserver.entries("client_connection") if e.get("connectionToken") == token]
        assert found, "SEB Server does not list the client."
        return found[0]
    with ev.step("SEB Server lists the client of the student as active"):
        seen = entry()
        ev.evidence("during the exam", f"{seen['status']}, {seen.get('examUserSessionId')}, {seen.get('seb_info')}")
        assert seen["status"] == "ACTIVE" and settings.get("users.student.username") in str(seen.get("examUserSessionId"))
    with ev.step("After SEB is closed the connection is closed too"):
        client.quit()
        seen = entry()
        ev.evidence("after closing", seen["status"])
        assert seen["status"] == "CLOSED", f"The connection is still {seen['status']}."
