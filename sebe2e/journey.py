"""The exam journey, as a list of stages.

The report is built from this list, so every stage shows up even if a test
file for it does not exist yet or was skipped. To add a stage, append an entry
here and put ``@stage("Sxx")`` on the test (see docs/05-adding-tests.md).
"""
from __future__ import annotations

from dataclasses import dataclass

SYSTEMS = {
    "moodle": "Moodle",
    "sebserver": "SEB Server",
    "integration": "Moodle ⇄ SEB Server",
    "sebclient": "SEB client",
}


@dataclass(frozen=True)
class Stage:
    id: str
    system: str
    title: str
    proves: str
    real_client_only: bool = False


JOURNEY: list[Stage] = [
    Stage("S00", "moodle", "Moodle is reachable",
          "The Moodle login page answers and looks like a Moodle."),
    Stage("S01", "sebserver", "SEB Server is reachable",
          "SEB Server answers on its web address."),
    Stage("S02", "moodle", "Moodle 5.x with SEB Server plugin installed",
          "Moodle reports a 5.x release and the SEB Server web service functions exist."),
    Stage("S03", "integration", "Moodle web service accepts the SEB Server token",
          "The token SEB Server uses can call Moodle's REST API."),
    Stage("S10", "moodle", "Test course, quiz and users exist",
          "A quiz with several pages and the test users are present in Moodle."),
    Stage("S20", "sebserver", "SEB Server administrator can sign in",
          "The SEB Server admin account works."),
    Stage("S21", "integration", "SEB Server is connected to Moodle",
          "An active Assessment Tool (LMS) setup of type 'Moodle with SEB Server plugin' exists and its connection test passes."),
    Stage("S22", "sebserver", "Exam template for Moodle exists",
          "A template that teachers can pick in the quiz settings is available."),
    Stage("S30", "moodle", "Teacher enables SEB Server in the quiz",
          "Using the quiz settings page, a teacher switches 'Enable SEB Server' on and saves."),
    Stage("S31", "integration", "Exam appears in SEB Server",
          "After saving, SEB Server has imported the quiz as an exam and created its configuration."),
    Stage("S32", "integration", "Quiz is locked to the SEB Server configuration",
          "Moodle now holds the SEB restriction (keys) that SEB Server pushed."),
    Stage("S40", "moodle", "Student without SEB is blocked",
          "A normal browser cannot start the quiz and sees the launch / download buttons."),
    Stage("S41", "sebclient", "Wrong SEB settings are blocked",
          "A browser that pretends to be SEB with the wrong key is refused."),
    Stage("S42", "sebclient", "SEB launch file signs the student in automatically",
          "The configuration file from Moodle opens the quiz and logs the student in without a password."),
    Stage("S43", "integration", "Administrators are not auto-logged in",
          "The launch link of a site administrator does not silently sign in; the normal login applies."),
    Stage("S50", "sebclient", "Quiz start page is shown inside SEB",
          "The student sees the quiz and its attempt button inside the (simulated) SEB."),
    Stage("S51", "sebclient", "Student can answer every page",
          "All pages of the quiz can be opened and answered, forwards and backwards."),
    Stage("S52", "sebclient", "Quiz can be submitted",
          "Submit all and finish works; the review and the records of Moodle show a finished attempt."),
    Stage("S53", "sebclient", "Exit SEB works after the quiz",
          "The quit link / exit button is offered after submission."),
    Stage("S60", "sebserver", "SEB Server sees the client connection",
          "SEB Server lists the student's client as active during the exam and as closed afterwards."),
    Stage("S70", "sebclient", "Real SEB client completed the exam",
          "A real Windows or macOS SEB client ran the whole exam (result file imported).",
          real_client_only=True),
]

BY_ID = {s.id: s for s in JOURNEY}

# A stage is skipped (with an explanation) when one of the stages it needs failed.
REQUIRES: dict[str, list[str]] = {
    "S02": ["S00"], "S03": ["S02"], "S10": ["S03"],
    "S20": ["S01"], "S21": ["S20", "S03"], "S22": ["S20"],
    "S30": ["S10", "S22"], "S31": ["S30", "S21"], "S32": ["S31"],
    "S40": ["S32"], "S41": ["S32"], "S42": ["S32"], "S43": ["S32"],
    "S50": ["S42"], "S51": ["S50"], "S52": ["S51"], "S53": ["S52"], "S60": ["S53"],
}
