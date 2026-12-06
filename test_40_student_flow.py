"""Stages S40-S53: what a student (and a teacher/admin) experiences, with a simulated SEB."""
from urllib.parse import urljoin, urlparse

import pytest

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
    resp = ctx.request.get(_to_http(link, moodle.base))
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
        ev.evidence("launch link", launch or "none")
        ev.evidence("configuration download link", config or "none")
        assert launch or config, "Neither a 'Start Safe Exam Browser' nor a download button is shown."
    shared["student_ctx"] = ctx
    shared["student_links"] = (launch, config)


@pytest.mark.stage("S41")
def test_wrong_keys_are_refused(ev, pw_browser, moodle, settings, shared, ms):
    ctx_student = shared["student_ctx"]
    launch, config = shared["student_links"]
    page0 = ctx_student.new_page()
    seb_config = _fetch_config(ctx_student, config or launch, moodle)
    page0.close()
    start = seb_config.get("startURL") or _quiz_url(moodle, shared)
    sim = settings.get("seb_simulation")
    ctx = new_seb_context(pw_browser, sim["user_agent_suffix"], "0" * 64, mode=sim.get("mode", "both"))
    page = ev.watch(ctx.new_page())
    page.set_default_timeout(ms)
    with ev.step("Open the quiz with a deliberately WRONG configuration key"):
        page.goto(_quiz_url(moodle, shared))
    with ev.step("The quiz cannot be started"):
        assert not page.locator(sel("moodle.quiz_start_attempt")).count(), \
            "A client with a wrong SEB key could start the attempt: the key check is not working."
        ev.evidence("start URL from the config", start)
    ctx.close()


def _open_in_seb(ev, pw_browser, moodle, settings, shared, ms, role_ctx, who):
    launch, config = _launch_links(role_ctx.pages[-1] if role_ctx.pages else role_ctx.new_page(), moodle)
    link = config or launch
    assert link, f"No SEB launch/download link available to {who}."
    seb_config = _fetch_config(role_ctx, link, moodle)
    key = config_key(seb_config)
    start = seb_config.get("startURL")
    assert start, "The SEB configuration contains no startURL."
    sim = settings.get("seb_simulation")
    seb_ctx = new_seb_context(pw_browser, sim["user_agent_suffix"], key, sim.get("browser_exam_key", ""), mode=sim.get("mode", "both"))
    page = ev.watch(seb_ctx.new_page())
    page.set_default_timeout(ms)
    page.goto(_to_http(start, moodle.base))
    page.wait_for_load_state("networkidle")
    return seb_ctx, page, key, start


@pytest.mark.stage("S42")
def test_student_autologin(ev, pw_browser, moodle, settings, shared, ms):
    ctx = shared["student_ctx"]
    ctx.new_page().goto(_quiz_url(moodle, shared))
    with ev.step("Open the SEB configuration like the SEB client would"):
        seb_ctx, page, key, start = _open_in_seb(ev, pw_browser, moodle, settings, shared, ms, ctx, "the student")
    ev.evidence("start URL", start)
    ev.evidence("config key", key)
    with ev.step("The student is signed in without typing a password"):
        uid = logged_in_user_id(page)
        ev.evidence("Moodle user id in SEB", uid)
        assert uid, "Nobody is signed in after opening the SEB start URL (automatic login did not work)."
        assert str(uid) == str(shared["uid_student"]), \
            f"Signed in as user {uid}, expected the student {shared['uid_student']}."
    shared["seb_ctx"], shared["seb_page"] = seb_ctx, page


@pytest.mark.stage("S43")
@pytest.mark.parametrize("role", ["teacher", "admin"])
def test_privileged_users_not_autologged(ev, pw_browser, moodle, settings, shared, ms, role):
    ctx = pw_browser.new_context(ignore_https_errors=True)
    page = ev.watch(ctx.new_page())
    page.set_default_timeout(ms)
    user = settings.get("moodle.admin_user") if role == "admin" else settings.get("users.teacher.username")
    pw = settings.get("moodle.admin_password") if role == "admin" else settings.get("users.password")
    with ev.step(f"Sign in as {role} in a normal browser and open the quiz"):
        login(page, moodle.base, user, pw, ms)
        page.goto(_quiz_url(moodle, shared))
    launch, config = _launch_links(page, moodle)
    ev.evidence(f"{role}: launch / download link", f"{launch or '-'} / {config or '-'}")
    if not (launch or config):
        ev.evidence(f"{role}", "no SEB launch link is offered to this role (also fine)")
        ctx.close()
        return
    with ev.step(f"Open the launch file in a fresh simulated SEB as {role}"):
        seb_ctx, seb_page, key, start = _open_in_seb(ev, pw_browser, moodle, settings, shared, ms, ctx, role)
    uid = logged_in_user_id(seb_page)
    ev.evidence(f"{role}: Moodle user id in SEB", uid)
    assert uid == 0, (f"The {role} was signed in automatically. Privileged users must log in normally "
                      "(otherwise a launch link could give admin access).")
    seb_ctx.close()
    ctx.close()


@pytest.mark.stage("S50")
def test_quiz_start_page(ev, moodle, shared):
    page = shared["seb_page"]
    ev.watch(page)
    with ev.step("Open the quiz inside SEB"):
        page.goto(_quiz_url(moodle, shared))
    with ev.step("The attempt button is available"):
        button = page.locator(sel("moodle.quiz_start_attempt")).first
        assert button.count(), "Inside SEB the quiz does not offer an attempt button."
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
def test_quit_link(ev, settings, shared):
    page = shared["finished_page"]
    ev.watch(page)
    expect = settings.get("seb_simulation.expect_quit_link", True)
    count = page.locator(sel("moodle.quit_seb_button")).count()
    ev.evidence("quit links on the page", count)
    if expect:
        assert count, ("No 'Exit Safe Exam Browser' link after the quiz. Enable the quit button/link "
                       "in the exam template in SEB Server (or set seb_simulation.expect_quit_link: false).")
