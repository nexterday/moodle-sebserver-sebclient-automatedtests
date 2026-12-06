"""A tiny fake Moodle + SEB Server, only used by './run.sh selftest'.

Purpose: prove that the test kit itself (runner, report, simulated SEB, selectors)
works, without Docker and without the real systems. It is NOT a copy of Moodle:
it imitates just enough pages and API calls for the journey. A green selftest says
"the kit is healthy", not "your real Moodle/SEB Server are healthy".

Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import plistlib
import re
import sys
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sebe2e.sebcrypto import config_key, request_hash  # noqa: E402

USERS = {"admin": ("Admin-Test-1!", 2, "admin"), "teacher1": ("Test-User-1!", 3, "teacher"),
         "student1": ("Test-User-1!", 4, "student"), "student2": ("Test-User-1!", 5, "student"),
         "sebserver_ws": ("Test-User-1!ws", 6, "ws")}
QUESTIONS = [["truefalse"], ["multichoice"], ["shortanswer", "numerical"], ["essay"], ["multichoice", "truefalse"]]
CMID, QUIZ_ID, COURSE_ID = 2, 1, 1
TOKEN = "mocktoken0123456789"

STATE = {"sessions": {}, "seb_enabled": False, "exam": None, "valid_keys": {}, "answers": {}, "attempt": None,
         "finished": False, "break": set()}
LOCK = threading.Lock()
BASE = {"moodle": "", "seb": ""}


def page(title, body, uid=0):
    return (f"<!doctype html><html><head><meta charset=utf-8><title>{html.escape(title)} | Moodle (mock)</title>"
            f"<script>window.M={{cfg:{{userId:{uid}}}}};</script></head><body><div class=moodle>Moodle {body}</div></body></html>")


def seb_config_for(user):
    start = f"{BASE['moodle']}/mod/quiz/accessrule/sebserver/autologin.php?u={user}"
    return {"originatorVersion": "SEB_Server_Mock", "startURL": start, "sendBrowserExamKey": True,
            "URLFilterEnable": False, "quitURL": f"{BASE['moodle']}/mod/quiz/quit.php"}


class MoodleHandler(BaseHTTPRequestHandler):
    server_version = "MockMoodle"

    def log_message(self, *a):  # quiet
        pass

    # -- helpers ----------------------------------------------------------------
    def user(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        sid = c.get("MoodleSession")
        return STATE["sessions"].get(sid.value) if sid else None

    def send(self, code, body="", ctype="text/html; charset=utf-8", headers=None):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, to, cookie=None):
        self.send(303, "", headers={"Location": to, **({"Set-Cookie": cookie} if cookie else {})})

    def login_as(self, username):
        sid = base64.urlsafe_b64encode(hashlib.sha256(f"{username}{len(STATE['sessions'])}".encode()).digest())[:16].decode()
        STATE["sessions"][sid] = username
        return f"MoodleSession={sid}; Path=/"

    def full_url(self):
        return BASE["moodle"] + self.path

    def seb_ok(self):
        """Is the request from a (simulated) SEB with a key we handed out?"""
        got = self.headers.get("X-SafeExamBrowser-ConfigKeyHash", "")
        url = self.full_url().split("#")[0]
        return any(request_hash(url, k) == got for k in STATE["valid_keys"])

    def form(self):
        n = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}

    # -- routes -----------------------------------------------------------------
    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        me = self.user()
        uid = USERS[me][1] if me else 0
        role = USERS[me][2] if me else None

        if u.path == "/login/index.php":
            return self.send(200, page("Log in", "<form method=post action=/login/index.php>"
                                        "<input id=username name=username><input id=password name=password type=password>"
                                        "<button id=loginbtn type=submit>Log in</button></form>", uid))
        if u.path == "/my/":
            return self.send(200, page("Dashboard", f"Dashboard of {me}", uid))
        if u.path == "/course/modedit.php":
            if role not in ("teacher", "admin"):
                return self.redirect("/login/index.php")
            enabled = "selected" if STATE["seb_enabled"] else ""
            return self.send(200, page("Quiz settings",
                "<form id=mform1 method=post action=/course/modedit.php><a href='#'>SEB Server</a>"
                f"<select id=id_sebserver_enabled name=sebserver_enabled><option value=0>No</option><option value=1 {enabled}>Yes</option></select>"
                "<select name=sebserver_template><option>E2E Template</option></select>"
                "<input type=submit id=id_submitbutton value='Save and display'></form>", uid))
        if u.path == "/mod/quiz/view.php":
            return self.quiz_view(me, uid, role)
        if u.path == "/mod/quiz/accessrule/sebserver/config.php":
            if not me:
                return self.redirect("/login/index.php")
            cfg = seb_config_for(me)
            STATE["valid_keys"][config_key(cfg)] = me
            return self.send(200, plistlib.dumps(cfg), "application/seb")
        if u.path == "/mod/quiz/accessrule/sebserver/autologin.php":
            who = q.get("u", "")
            if not self.seb_ok():
                return self.send(403, page("Blocked", "This quiz requires Safe Exam Browser (quizaccess_seb)"))
            if who in USERS and USERS[who][2] == "student":
                return self.redirect(f"/mod/quiz/view.php?id={CMID}", self.login_as(who))
            return self.redirect("/login/index.php")   # privileged: no auto-login
        if u.path == "/mod/quiz/attempt.php":
            return self.attempt_page(me, uid, int(q.get("page", 0)))
        if u.path == "/mod/quiz/summary.php":
            if not self.seb_ok():
                return self.send(403, page("Blocked", "requires Safe Exam Browser"))
            return self.send(200, page("Summary", "<h1>Summary of attempt</h1><button id=sub type=button "
                "onclick=\"document.getElementById('m').style.display='block'\">Submit all and finish</button>"
                "<div id=m class=modal style='display:none'><div class=modal-footer>"
                "<form method=post action=/mod/quiz/processattempt.php><button class='btn-primary' type=submit>Submit all and finish</button></form>"
                "</div></div>", uid))
        if u.path == "/mod/quiz/review.php":
            return self.send(200, page("Review", "<table class='generaltable quizreviewsummary'><tr><td>State</td><td>Finished</td></tr>"
                                       "<tr><td>Grade</td><td>8.00 out of 10.00</td></tr></table>"
                                       f"<a href='{BASE['moodle']}/mod/quiz/quit.php'>Exit Safe Exam Browser</a>", uid))
        return self.send(404, page("Not found", "no such page"))

    def quiz_view(self, me, uid, role):
        if not me:
            return self.redirect("/login/index.php")
        locked = STATE["seb_enabled"] and role == "student" and not self.seb_ok()
        if locked:
            cfgurl = "/mod/quiz/accessrule/sebserver/config.php"
            return self.send(200, page("Quiz", "<h1>Probeklausur Analysis I</h1><div class=alert>This quiz requires the use of "
                                       "Safe Exam Browser.</div>"
                                       f"<a href='sebs://moodle.test/launch'>Start Safe Exam Browser</a> "
                                       f"<a href='{cfgurl}'>Download SEB Server configuration file</a>", uid))
        extra = ""
        if role in ("teacher", "admin") and STATE["seb_enabled"]:
            extra = "<a href='/mod/quiz/accessrule/sebserver/config.php'>Download SEB Server configuration file</a>"
        return self.send(200, page("Quiz", f"<h1>Probeklausur Analysis I</h1>{extra}<form method=post action=/mod/quiz/startattempt.php>"
                                   "<button type=submit>Attempt quiz</button></form>", uid))

    def attempt_page(self, me, uid, pg):
        if STATE["seb_enabled"] and not self.seb_ok():
            return self.send(403, page("Blocked", "requires Safe Exam Browser"))
        ans = STATE["answers"]
        out = []
        for i, t in enumerate(QUESTIONS[pg]):
            key = f"q{pg}_{i}"
            v = ans.get(key, "")
            if t == "truefalse":
                body = f"<input type=radio name={key} value=1 {'checked' if v else ''}> True <input type=radio name={key} value=0> False"
            elif t == "multichoice":
                body = "".join(f"<input type=radio name={key} value={k} {'checked' if v == str(k) else ''}> opt{k} " for k in range(4))
            elif t == "essay":
                body = f"<textarea name={key}>{html.escape(v)}</textarea>"
            else:
                body = f"<input type=text name={key} value='{html.escape(v)}'>"
            out.append(f"<div class='que {t}'>{body}</div>")
        prev = f"<input type=submit name=previous value='Previous page'>" if pg > 0 else ""
        last = pg == len(QUESTIONS) - 1
        nxt = f"<input type=submit name=next value='{'Finish attempt ...' if last else 'Next page'}'>"
        return self.send(200, page(f"Page {pg + 1}", f"<form method=post action='/mod/quiz/processattempt.php?page={pg}'>"
                                   f"{''.join(out)}{prev}{nxt}</form>", uid))

    def do_POST(self):
        u = urlparse(self.path)
        data = self.form()
        if u.path == "/login/index.php":
            u_, p_ = data.get("username"), data.get("password")
            if u_ in USERS and USERS[u_][0] == p_:
                return self.redirect("/my/", self.login_as(u_))
            return self.send(200, page("Log in", "<div id=loginerrormessage class=loginerrors>Invalid login</div>"))
        if u.path == "/login/token.php":
            u_, p_ = data.get("username"), data.get("password")
            if u_ in USERS and USERS[u_][0] == p_:
                return self.send(200, json.dumps({"token": "user-" + u_}), "application/json")
            return self.send(200, json.dumps({"error": "Invalid login"}), "application/json")
        if u.path == "/course/modedit.php":
            STATE["seb_enabled"] = data.get("sebserver_enabled") == "1"
            if STATE["seb_enabled"] and "no_import" not in STATE["break"]:
                STATE["exam"] = {"id": 1, "name": "Probeklausur Analysis I", "status": "RUNNING"}
                # SEB Server pushes the keys to Moodle once the exam runs.
                for who, (_, _, role) in USERS.items():
                    if role in ("student", "teacher", "admin"):
                        STATE["valid_keys"][config_key(seb_config_for(who))] = who
            return self.redirect("/my/")
        if u.path == "/mod/quiz/startattempt.php":
            STATE["attempt"] = 1
            return self.redirect("/mod/quiz/attempt.php?attempt=1&page=0")
        if u.path == "/mod/quiz/processattempt.php":
            pg = int(parse_qs(u.query).get("page", [0])[0])
            if "sub" not in data and not any(k in data for k in ("next", "previous")) and not data:
                STATE["finished"] = True
                return self.redirect("/mod/quiz/review.php?attempt=1")
            for k, v in data.items():
                if k.startswith("q"):
                    STATE["answers"][k] = v
            if "next" in data:
                if pg == len(QUESTIONS) - 1:
                    return self.redirect("/mod/quiz/summary.php?attempt=1")
                return self.redirect(f"/mod/quiz/attempt.php?attempt=1&page={pg + 1}")
            if "previous" in data:
                return self.redirect(f"/mod/quiz/attempt.php?attempt=1&page={pg - 1}")
            STATE["finished"] = True
            return self.redirect("/mod/quiz/review.php?attempt=1")
        if u.path == "/webservice/rest/server.php":
            return self.ws(data)
        return self.send(404, "")

    def ws(self, d):
        fn = d.get("wsfunction")
        if d.get("wstoken") != TOKEN and not str(d.get("wstoken", "")).startswith("user-"):
            return self.send(200, json.dumps({"exception": "moodle_exception", "errorcode": "invalidtoken", "message": "Invalid token"}), "application/json")
        funcs = ["core_webservice_get_site_info", "quizaccess_sebserver_get_exams", "quizaccess_sebserver_set_restriction",
                 "quizaccess_sebserver_get_restriction"]
        if fn == "core_webservice_get_site_info":
            out = {"username": "sebserver_ws", "sitename": "SEB E2E Moodle (mock)", "release": "5.0.2 (Build: mock)",
                   "functions": [{"name": f} for f in funcs]}
        elif fn == "core_course_get_courses_by_field":
            out = {"courses": [{"id": COURSE_ID, "shortname": d.get("value")}]}
        elif fn == "mod_quiz_get_quizzes_by_courses":
            out = {"quizzes": [{"id": QUIZ_ID, "coursemodule": CMID, "name": "Probeklausur Analysis I"}]}
        elif fn == "core_user_get_users_by_field":
            name = d.get("values[0]")
            out = [{"id": USERS[name][1], "username": name}] if name in USERS else []
        elif fn == "mod_quiz_get_user_attempts":
            out = {"attempts": [{"id": 1, "state": "finished" if STATE["finished"] else "inprogress"}] if STATE["attempt"] else []}
        elif fn == "quizaccess_sebserver_get_restriction":
            out = {"browser_keys": [], "config_keys": list(STATE["valid_keys"].keys())[:1] if STATE["seb_enabled"] else []}
        else:
            out = {"exception": "moodle_exception", "errorcode": "invalidfunction", "message": fn}
        return self.send(200, json.dumps(out), "application/json")


class SebHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj, ctype="application/json"):
        data = obj.encode() if isinstance(obj, str) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/":
            return self.send(200, "<html>SEB Server (mock)</html>", "text/html")
        auth = self.headers.get("Authorization", "")
        if auth != "Bearer seb-mock-token":
            return self.send(401, {"error": "unauthorized"})
        if p == "/admin-api/v1/lms-setup":
            return self.send(200, {"content": [{"id": 1, "name": "Moodle E2E", "lmsType": "MOODLE_PLUGIN", "active": True}]})
        if p == "/admin-api/v1/exam-template":
            return self.send(200, {"content": [{"id": 1, "name": "E2E Template"}]})
        if p == "/admin-api/v1/exam":
            return self.send(200, {"content": [STATE["exam"]] if STATE["exam"] else []})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path == "/oauth/token":
            basic = base64.b64decode(self.headers.get("Authorization", "Basic ")[6:] or b"").decode(errors="ignore")
            if basic == "guiClient:somePW":
                return self.send(200, {"access_token": "seb-mock-token", "token_type": "bearer"})
        return self.send(401, {"error": "invalid_grant"})


def start(moodle_port=18000, seb_port=18080, host="127.0.0.1", break_flags=()):
    BASE["moodle"] = f"http://{host}:{moodle_port}"
    BASE["seb"] = f"http://{host}:{seb_port}"
    STATE["break"] = set(break_flags)
    servers = [ThreadingHTTPServer((host, moodle_port), MoodleHandler), ThreadingHTTPServer((host, seb_port), SebHandler)]
    for s in servers:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    return servers


def provision_file(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"webservice": {"token": TOKEN, "username": "sebserver_ws", "password": "x"},
                                "quiz": {"id": QUIZ_ID, "cmid": CMID, "pages": len(QUESTIONS)}}), encoding="utf-8")


if __name__ == "__main__":
    start()
    print("mock stack on :18000 / :18080")
    threading.Event().wait()
