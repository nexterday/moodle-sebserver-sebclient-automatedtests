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
        return requests.get(self.base + path, timeout=self.timeout, allow_redirects=kw.pop("allow_redirects", True), **kw)

    def ws(self, function: str, token: str | None = None, **params: Any) -> Any:
        token = token or self.provision["webservice"]["token"]
        data = {"wstoken": token, "wsfunction": function, "moodlewsrestformat": "json", **params}
        r = requests.post(f"{self.base}/webservice/rest/server.php", data=data, timeout=self.timeout)
        r.raise_for_status()
        body = r.json()
        if isinstance(body, dict) and body.get("exception"):
            raise ApiError(f"{body.get('errorcode')}: {body.get('message')} (function {function})")
        return body

    def user_token(self, username: str, password: str, service: str = "moodle_mobile_app") -> str:
        r = requests.post(f"{self.base}/login/token.php", timeout=self.timeout,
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
        "info": "/admin-api/v1/info",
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
                         headers={"Authorization": f"Bearer {self.token()}"})
        if r.status_code != 200:
            raise ApiError(f"GET {path} -> {r.status_code}: {r.text[:200]}")
        return r.json()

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
        for entry in self._entries(self.get(key)):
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


def mask(text: str) -> str:
    return re.sub(r"(?i)(token|secret|password)=([^&\s]+)", r"\1=••••••", text)
