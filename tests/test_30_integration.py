"""Stages S30-S32: a teacher turns SEB Server on for the quiz and the systems sync."""
import time

import pytest

from sebe2e.ui import login, sel


@pytest.mark.stage("S30")
def test_teacher_enables_sebserver(ev, pw_browser, moodle, settings, shared, ms):
    teacher = settings.get("users.teacher.username")
    password = settings.get("users.password")
    ctx = pw_browser.new_context(ignore_https_errors=True)
    page = ev.watch(ctx.new_page())
    page.set_default_timeout(ms)
    with ev.step(f"Sign in as teacher '{teacher}'"):
        login(page, moodle.base, teacher, password, ms)
    with ev.step("Open the quiz settings page"):
        page.goto(f"{moodle.base}/course/modedit.php?update={shared['cmid']}")
    with ev.step("Open the 'SEB Server' section and switch it on"):
        header = page.locator(sel("moodle.sebserver_section_header")).first
        if header.count():
            header.click()
        enable = page.locator(sel("moodle.sebserver_enable_select")).first
        assert enable.count(), ("The SEB Server section is not in the quiz settings. Is the plugin installed "
                                "and is the 'canusesebserver' capability given to teachers?")
        enable.select_option(label="Yes")
    with ev.step(f"Choose exam template '{settings.get('sebserver.exam_template_name')}'"):
        template = page.locator(sel("moodle.sebserver_template_select")).first
        if template.count():
            template.select_option(label=settings.get("sebserver.exam_template_name"))
    with ev.step("Type a password for leaving SEB, if the plugin asks for one"):
        secret = page.locator(sel("moodle.sebserver_quit_password")).first
        if secret.count() and secret.is_enabled():
            secret.fill(settings.get("course.quit_password", "Quit-Test-1!"))
    with ev.step("Save and return to the course"):
        page.locator(sel("moodle.sebserver_save_button")).first.click()
        page.wait_for_load_state("networkidle")
        assert "modedit.php" not in page.url or not page.locator(".invalid-feedback:visible, .alert-danger").count(), \
            "Moodle showed an error when saving the quiz settings."
    ev.evidence("saved at", page.url)
    with ev.step("Open the quiz: with this first visit the plugin reports it to SEB Server"):
        response = page.goto(f"{moodle.base}/mod/quiz/view.php?id={shared['cmid']}", timeout=3 * ms)
        text = page.locator("body").inner_text()
        assert response.ok and " ERROR " not in text, f"The quiz page shows an error: {text[:500]}"
    ctx.close()


@pytest.mark.stage("S31")
def test_exam_appears_in_sebserver(ev, sebserver, settings, shared):
    name = shared.get("quiz_name") or settings.get("course.quiz_name")
    seconds = int(settings.get("timeouts.exam_import_seconds", 90))
    with ev.step(f"Wait up to {seconds} s for exam '{name}' in SEB Server"):
        exam = sebserver.wait_for_exam(name, seconds)
    assert exam, f"Exam '{name}' was not found in SEB Server after {seconds} s."
    ev.evidence("exam entry", str(exam)[:400])
    shared["exam"] = exam


@pytest.mark.stage("S32")
def test_quiz_locked(ev, moodle, shared):
    with ev.step("Ask Moodle which SEB keys are set for the quiz"):
        # SEB Server sends the keys a moment after it has imported the exam.
        deadline = time.time() + 60
        while True:
            body = moodle.ws("quizaccess_sebserver_get_restriction", quizid=shared["quiz_id"])
            keys = [k for entry in body.get("data", []) for k in entry["browserkeys"] + entry["configkeys"]]
            if keys or time.time() > deadline:
                break
            time.sleep(3)
    ev.evidence("restriction answer", str(body)[:300])
    assert keys, ("Moodle returned no SEB keys for the quiz: SEB Server has not pushed the restriction yet "
                  "(it does so once the exam is running). " + str(body.get("warnings") or ""))
