"""Small API clients for Moodle and SEB Server (standard library + requests)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import requests

from .config import ROOT, ConfigError, Settings


class ApiError(Exception):
    pass


class Moodle:
    def __init__(self, cfg: Settings):
        self.base = cfg.get("moodle.url").rstrip("/")
        # Address for programs: the certificate of the built-in Moodle is home-made, so only browsers use HTTPS there.
        self.api_base = cfg.get("moodle.internal_url", "").rstrip("/") or self.base
        self.timeout = cfg.get("timeouts.http_seconds", 20)
        self.cfg = cfg
        self._provision: dict[str, Any] | None = None

    # -- provisioning info written by docker/moodle/provision.php ---------------
    @property
    def provision(self) -> dict[str, Any]:
        if self._provision is None:
            path = ROOT / self.cfg.get("moodle.state_file")
            if not path.exists():
                raise ConfigError(
                    f"{path} does not exist yet. Moodle writes it when its first start is complete.\n"
                    "Run './run.sh status' - Moodle must say 'healthy' - or './run.sh provision'."
                )
            self._provision = json.loads(path.read_text(encoding="utf-8"))
        return self._provision

    def get(self, path: str, **kw: Any) -> requests.Response:
        return requests.get(self.api_base + path, timeout=self.timeout, allow_redirects=kw.pop("allow_redirects", True), **kw)

    def ws(self, function: str, token: str | None = None, **params: Any) -> Any:
        token = token or self.provision["webservice"]["token"]
        data = {"wstoken": token, "wsfunction": function, "moodlewsrestformat": "json", **params}
        r = requests.post(f"{self.api_base}/webservice/rest/server.php", data=data, timeout=self.timeout)
        r.raise_for_status()
        body = r.json()
        if isinstance(body, dict) and body.get("exception"):
            raise ApiError(f"{body.get('errorcode')}: {body.get('message')} (function {function})")
        return body

    def user_token(self, username: str, password: str, service: str = "moodle_mobile_app") -> str:
        r = requests.post(f"{self.api_base}/login/token.php", timeout=self.timeout,
                          data={"username": username, "password": password, "service": service})
        body = r.json()
        if "token" not in body:
            raise ApiError(f"Could not get a token for {username}: {body.get('error') or body}")
        return body["token"]

    def release(self) -> str:
        info = self.ws("core_webservice_get_site_info")
        return f"{info.get('release', '?')}"

    def functions(self) -> set[str]:
        info = self.ws("core_webservice_get_site_info")
        return {f["name"] for f in info.get("functions", [])}


class SebServer:
    """Client for SEB Server's admin REST API (the one its own GUI uses).

    The paths below follow SEB Server's public API naming. If your version differs,
    run './run.sh discover' - it tries a list of candidates and prints what works -
    and put the working paths into config/settings.yaml under sebserver.api_paths.
    """

    DEFAULT_PATHS = {
        "token": "/oauth/token",
        "lms_setup": "/admin-api/v1/lms-setup",
        "exam": "/admin-api/v1/exam",
        "exam_template": "/admin-api/v1/exam-template",
        "client_connection": "/admin-api/v1/seb-client-connection",
        "institution": "/admin-api/v1/institution",
        "configuration": "/admin-api/v1/configuration-node",
    }

    def __init__(self, cfg: Settings):
        self.base = cfg.get("sebserver.url").rstrip("/")
        self.cfg = cfg
        self.timeout = cfg.get("timeouts.http_seconds", 20)
        self.paths = {**self.DEFAULT_PATHS, **(cfg.get("sebserver.api_paths", {}) or {})}
        self._token: str | None = None

    def reachable(self) -> requests.Response:
        return requests.get(self.base + "/", timeout=self.timeout, allow_redirects=True)

    def token(self) -> str:
        if self._token:
            return self._token
        r = requests.post(
            self.base + self.paths["token"], timeout=self.timeout,
            auth=(self.cfg.get("sebserver.api_client_id"), self.cfg.get("sebserver.api_client_secret")),
            data={"grant_type": "password", "username": self.cfg.get("sebserver.admin_user"),
                  "password": self.cfg.get("sebserver.admin_password")},
        )
        if r.status_code != 200:
            raise ApiError(f"401/{r.status_code} Unauthorized: SEB Server refused the login "
                           f"(POST {self.paths['token']}): {r.text[:200]}")
        self._token = r.json()["access_token"]
        return self._token

    def get(self, path_key_or_path: str, **params: Any) -> Any:
        path = self.paths.get(path_key_or_path, path_key_or_path)
        r = requests.get(self.base + path, params=params or None, timeout=self.timeout,
                         headers={"Authorization": f"Bearer {self.token()}",
                                  # SEB Server refuses requests without it, also those that only read.
                                  "Content-Type": "application/x-www-form-urlencoded"})
        if r.status_code != 200:
            raise ApiError(f"GET {path} -> {r.status_code}: {r.text[:200]}")
        return r.json()

    def create(self, path_key_or_path: str, values: dict[str, Any]) -> dict[str, Any]:
        path = self.paths.get(path_key_or_path, path_key_or_path)
        r = requests.post(self.base + path, data=values, timeout=self.timeout,
                          headers={"Authorization": f"Bearer {self.token()}",
                                   "Content-Type": "application/x-www-form-urlencoded"})
        if r.status_code not in (200, 201):
            raise ApiError(f"POST {path} -> {r.status_code}: {r.text[:200]}")
        return r.json()

    def entries(self, path_key_or_path: str) -> list[dict[str, Any]]:
        return self._entries(self.get(path_key_or_path, page_size=100))

    @staticmethod
    def _entries(body: Any) -> list[dict[str, Any]]:
        if isinstance(body, list):
            return body
        if isinstance(body, dict):
            for key in ("content", "entries", "items", "data"):
                if isinstance(body.get(key), list):
                    return body[key]
        return []

    def find_by_name(self, key: str, name: str) -> dict[str, Any] | None:
        for entry in self.entries(key):
            if name.lower() in json.dumps(entry, ensure_ascii=False).lower():
                return entry
        return None

    def wait_for_exam(self, name: str, seconds: int) -> dict[str, Any] | None:
        deadline = time.time() + seconds
        while time.time() < deadline:
            try:
                exam = self.find_by_name("exam", name)
            except ApiError:
                exam = None
            if exam:
                return exam
            time.sleep(3)
        return None


class SebClient:
    """The part of Safe Exam Browser that talks to SEB Server: sign in, choose the exam, get its configuration, report back.

    The file a student downloads from Moodle holds the address of SEB Server and the account for this exchange."""

    def __init__(self, connection: dict[str, Any], timeout: int = 20):
        self.settings = connection["sebServerConfiguration"]
        self.base = connection["sebServerURL"].rstrip("/")
        self.timeout = timeout
        found = requests.get(self.base + self.settings["apiDiscovery"], timeout=timeout)
        if found.status_code != 200:
            raise ApiError(f"GET {self.settings['apiDiscovery']} -> {found.status_code}: {found.text[:200]}")
        self.paths = {e["name"]: e["location"] for v in found.json()["api-versions"] for e in v["endpoints"]}
        r = requests.post(self.base + self.paths["access-token-endpoint"], timeout=timeout,
                          auth=(self.settings["clientName"], self.settings["clientSecret"]),
                          data={"grant_type": "client_credentials", "scope": "read write"})
        if r.status_code != 200:
            raise ApiError(f"SEB Server refused the account of the SEB client: {r.status_code} {r.text[:200]}")
        self.headers = {"Authorization": f"Bearer {r.json()['access_token']}",
                        "Content-Type": "application/x-www-form-urlencoded"}
        self.browser_exam_key = ""

    def _call(self, method: str, endpoint: str, **kw: Any) -> requests.Response:
        r = requests.request(method, self.base + self.paths[endpoint], headers=self.headers, timeout=self.timeout, **kw)
        if r.status_code not in (200, 204):
            raise ApiError(f"{method} {self.paths[endpoint]} -> {r.status_code}: {r.text[:200]}")
        return r

    def connect(self) -> dict[str, Any]:
        """Announce the client and return the exam it is meant for: examId, name and url."""
        exam = self.settings.get("exam", "")
        r = self._call("POST", "seb-handshake-endpoint", data={
            "institutionId": self.settings["institution"], "examId": exam, "client_id": "E2E-Simulator",
            "seb_os_name": "Simulator", "seb_version": "3.9.0", "seb_machine_name": "e2e"})
        self.headers["SEBConnectionToken"] = r.headers["SEBConnectionToken"]
        self.browser_exam_key = r.headers.get("SEBServerBEK", "")
        exams = [e for e in r.json() if not exam or str(e["examId"]) == str(exam)]
        if not exams:
            raise ApiError(f"SEB Server offers no running exam to this client (expected exam {exam or 'any'}).")
        return exams[0]

    def exam_config(self, exam_id: str) -> bytes:
        return self._call("GET", "seb-configuration-endpoint", params={"examId": exam_id}).content

    def started(self, exam_id: str, user: str) -> None:
        """What SEB does once the exam page is open: name the person, then send the first sign of life."""
        self._call("PUT", "seb-handshake-endpoint", data={"examId": exam_id, "seb_user_session_id": user})
        self._call("POST", "seb-ping-endpoint", data={"timestamp": int(time.time() * 1000), "ping-number": 1})

    def quit(self) -> None:
        self._call("DELETE", "seb-handshake-endpoint")


def mask(text: str) -> str:
    return re.sub(r"(?i)(token|secret|password|key)=([^&\s]+)", r"\1=••••••", text)
