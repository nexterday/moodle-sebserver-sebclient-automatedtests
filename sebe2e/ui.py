"""Helpers for driving Moodle pages. All selectors come from config/selectors.yaml."""
from __future__ import annotations

from typing import Any

import yaml

from .config import ROOT

_SELECTORS: dict[str, Any] | None = None


def selectors() -> dict[str, Any]:
    global _SELECTORS
    if _SELECTORS is None:
        _SELECTORS = yaml.safe_load((ROOT / "config" / "selectors.yaml").read_text(encoding="utf-8"))
    return _SELECTORS


def sel(name: str) -> str:
    group, _, key = name.partition(".")
    try:
        return selectors()[group][key]
    except KeyError as exc:
        raise KeyError(f"selector '{name}' is not defined in config/selectors.yaml") from exc


def login(page, base: str, username: str, password: str, timeout_ms: int) -> None:
    error = page.locator(".loginerrors, #loginerrormessage")
    # On a Moodle that has just been started the session can change while the page still loads,
    # and the form is refused once although the password is right.
    for _ in range(2):
        page.goto(f"{base}/login/index.php", timeout=timeout_ms)
        page.wait_for_load_state("networkidle")
        page.fill(sel("moodle.login_username"), username, timeout=timeout_ms)
        page.fill(sel("moodle.login_password"), password, timeout=timeout_ms)
        page.click(sel("moodle.login_submit"), timeout=timeout_ms)
        page.wait_for_load_state("domcontentloaded")
        if not ("/login/index.php" in page.url and error.count()):
            break
    else:
        raise AssertionError(f"Login of '{username}' failed: Moodle showed a login error.")


def logged_in_user_id(page) -> int:
    """Moodle's own JavaScript config knows who is logged in (0 = nobody)."""
    try:
        return int(page.evaluate("() => (window.M && M.cfg && Number(M.cfg.userId)) || 0"))
    except Exception:
        return 0


def answer_question(page, que, qtype_hint: str = "") -> str:
    """Answers one question block (".que") whatever its type; returns the type found."""
    classes = que.get_attribute("class") or ""
    if "truefalse" in classes:
        que.locator("input[type=radio]").first.check()
        return "truefalse"
    if "multichoice" in classes:
        que.locator("input[type=radio], input[type=checkbox]").first.check()
        return "multichoice"
    if "shortanswer" in classes or "numerical" in classes:
        que.locator("input[type=text]").first.fill("2" if "numerical" in classes else "frog")
        return "numerical" if "numerical" in classes else "shortanswer"
    if "essay" in classes:
        area = que.locator("textarea:visible")
        if area.count():
            area.first.fill("Automated test answer.")
        else:
            frame = que.frame_locator("iframe[id$=_ifr]")
            frame.locator("body").fill("Automated test answer.")
        return "essay"
    # Unknown type: try the generic way, never fail silently.
    inputs = que.locator("input[type=radio], input[type=checkbox], input[type=text], textarea:visible")
    if inputs.count():
        first = inputs.first
        if (first.get_attribute("type") or "") in ("radio", "checkbox"):
            first.check()
        else:
            first.fill("1")
        return "generic"
    raise AssertionError("A question of an unknown type was found and could not be answered "
                         f"(CSS classes: '{classes}'). Add support in sebe2e/ui.py:answer_question.")
