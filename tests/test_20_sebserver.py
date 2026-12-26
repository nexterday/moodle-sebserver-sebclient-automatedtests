"""Stages S20-S22: SEB Server itself, and its link to Moodle."""
import pytest



@pytest.mark.stage("S20")
def test_admin_login(ev, sebserver):
    with ev.step("Request an access token for the administrator"):
        token = sebserver.token()
    ev.evidence("token received", "yes (" + str(len(token)) + " characters)")
    assert token


@pytest.mark.stage("S21")
def test_assessment_tool_connected(ev, sebserver, settings):
    name = settings.get("sebserver.assessment_tool_name")
    with ev.step(f"Find the Assessment Tool setup '{name}'"):
        entry = sebserver.find_by_name("lms_setup", name)
    assert entry, (f"No Assessment Tool (LMS) setup called '{name}' in SEB Server. "
                   "Create it (docs/01-quickstart.md, step 3) or run ./run.sh provision-seb.")
    ev.evidence("setup entry", f"{entry.get('id')}: {entry.get('name')}, {entry.get('lmsUrl', '')}")
    with ev.step("It is active and of type Moodle with plugin"):
        active = entry.get("active", entry.get("isActive", True))
        assert active in (True, "true", 1), "The setup exists but is not activated."
        lms_type = str(entry.get("lmsType", entry.get("lms_type", "")))
        if lms_type:
            ev.evidence("type", lms_type)
            assert "MOODLE" in lms_type.upper(), f"Setup type is '{lms_type}', expected a Moodle type."
    with ev.step("SEB Server's own test of the connection passes"):
        errors = sebserver.get(f"{sebserver.paths['lms_setup']}/test/{entry['id']}").get("errors", [])
        assert not errors, f"SEB Server cannot use the web services of Moodle: {errors}"


@pytest.mark.stage("S22")
def test_exam_template(ev, sebserver, settings):
    name = settings.get("sebserver.exam_template_name")
    with ev.step(f"Find the exam template '{name}'"):
        entry = sebserver.find_by_name("exam_template", name)
    assert entry, (f"No exam template called '{name}' in SEB Server. Teachers could not pick one "
                   "in the quiz settings. See docs/01-quickstart.md, step 7.")
    ev.evidence("template entry", str(entry)[:300])
