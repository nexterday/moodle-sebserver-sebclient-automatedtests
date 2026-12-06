"""Stages S30-S32: a teacher turns SEB Server on for the quiz and the systems sync."""
import pytest

from sebe2e.clients import ApiError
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
    with ev.step("Save and return to the course"):
        page.locator(sel("moodle.sebserver_save_button")).first.click()
        page.wait_for_load_state("networkidle")
        assert "modedit.php" not in page.url or not page.locator(".invalid-feedback:visible, .alert-danger").count(), \
            "Moodle showed an error when saving the quiz settings."
    ev.evidence("saved at", page.url)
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
    functions = shared.get("moodle_functions") or moodle.functions()
    if "quizaccess_sebserver_get_restriction" not in functions:
        pytest.skip("Plugin function quizaccess_sebserver_get_restriction is not available.")
    with ev.step("Ask Moodle which SEB keys are set for the quiz"):
        try:
            body = moodle.ws("quizaccess_sebserver_get_restriction",
                             **{"course_id": shared["course_id"], "quiz_id": shared["quiz_id"]})
        except Exception as exc:
            if "invalidparameter" in str(exc).lower() or "missing" in str(exc).lower():
                pytest.skip("The plugin's function expects other parameter names than this kit uses. "
                            "Adjust tests/test_30_integration.py (see docs/05-adding-tests.md).")
            raise
    ev.evidence("restriction answer", str(body)[:300])
    keys = (body.get("browser_keys") or []) + (body.get("config_keys") or []) if isinstance(body, dict) else []
    assert keys, ("Moodle returned no SEB keys for the quiz: SEB Server has not pushed the restriction yet "
                  "(it does so once the exam is running).")
