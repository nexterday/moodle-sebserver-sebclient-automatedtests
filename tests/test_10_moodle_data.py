"""Stage S10: the data the exam journey needs is in Moodle."""
import pytest


@pytest.mark.stage("S10")
def test_course_quiz_users(ev, moodle, settings, shared):
    prov = moodle.provision
    shortname = settings.get("course.shortname")
    with ev.step("Sign in to the web services as the administrator"):
        token = moodle.user_token(settings.get("moodle.admin_user"), settings.get("moodle.admin_password"))
    with ev.step(f"Find course '{shortname}'"):
        courses = moodle.ws("core_course_get_courses_by_field", token=token, field="shortname", value=shortname)
        assert courses.get("courses"), f"Course '{shortname}' does not exist. Run ./run.sh provision."
        course = courses["courses"][0]
    with ev.step("Find the quiz in that course"):
        quizzes = moodle.ws("mod_quiz_get_quizzes_by_courses", token=token, **{"courseids[0]": course["id"]})
        wanted = settings.get("course.quiz_name")
        quiz = next((q for q in quizzes.get("quizzes", []) if q["name"] == wanted), None)
        assert quiz, f"Quiz '{wanted}' not found in course {shortname}."
    with ev.step("Find the test users"):
        for key in ("teacher", "student", "student2"):
            username = settings.get(f"users.{key}.username")
            found = moodle.ws("core_user_get_users_by_field", token=token, field="username", **{"values[0]": username})
            assert found, f"User '{username}' does not exist."
            shared[f"uid_{key}"] = found[0]["id"]
    ev.evidence("course id", course["id"])
    ev.evidence("quiz id / course module id", f"{quiz['id']} / {quiz['coursemodule']}")
    ev.evidence("expected pages", len(settings.get("course.pages")))
    shared.update(course_id=course["id"], quiz_id=quiz["id"], cmid=quiz["coursemodule"], quiz_name=wanted)
    assert prov["quiz"]["cmid"] == quiz["coursemodule"], "provision file and Moodle disagree about the quiz (reset?)"
