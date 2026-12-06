"""A browser that behaves like Safe Exam Browser towards the server.

It is Chromium with
* a user-agent that ends in the SEB marker, and
* the ``X-SafeExamBrowser-ConfigKeyHash`` header (and, if a Browser Exam Key is
  configured, ``X-SafeExamBrowser-RequestHash``) added to every request, computed
  from the URL of that request exactly as the real SEB does.

It cannot lock the computer or prove the SEB application is genuine - that is
what the real-client runner (docs/06-real-seb-clients.md) is for.
"""
from __future__ import annotations

import json
from typing import Any
from urllib.parse import urljoin

from playwright.sync_api import BrowserContext, Route

from pathlib import Path

from .sebcrypto import request_hash

JSAPI_JS = (Path(__file__).parent / "seb_jsapi.js").read_text(encoding="utf-8")

CK_HEADER = "X-SafeExamBrowser-ConfigKeyHash"
BEK_HEADER = "X-SafeExamBrowser-RequestHash"


def new_seb_context(browser, ua_suffix: str, config_key: str, bek: str = "", mode: str = "both",
                    **kw: Any) -> BrowserContext:
    """mode: "both" (default: JS API + headers), "jsapi" (JS API only) or "headers" (headers only).

    Real SEB offers the keys to the page through its JavaScript API
    (window.SafeExamBrowser.security.configKey / browserExamKey / updateKeys) as the standard way
    and sends the request headers as the fallback. "both" covers both paths."""
    probe = browser.new_page()
    default_ua = probe.evaluate("navigator.userAgent")
    probe.close()
    ctx = browser.new_context(ignore_https_errors=True, user_agent=f"{default_ua} {ua_suffix}", **kw)

    def handler(route: Route) -> None:
        req = route.request
        headers = dict(req.headers)
        if mode == "jsapi":
            route.continue_()
            return
        headers[CK_HEADER.lower()] = request_hash(req.url, config_key)
        if bek:
            headers[BEK_HEADER.lower()] = request_hash(req.url, bek)
        # Chromium re-uses the FIRST request's headers on redirects, but real SEB
        # hashes every request's own URL. So we fetch without following redirects
        # and turn a redirect into a tiny page that navigates to the target; that
        # navigation is a fresh request and gets its own correct hash.
        resp = route.fetch(headers=headers, max_redirects=0)
        if 300 <= resp.status < 400 and resp.headers.get("location"):
            target = urljoin(req.url, resp.headers["location"])
            hdrs = {k: v for k, v in resp.headers.items() if k.lower() in ("set-cookie",)}
            route.fulfill(status=200, headers=hdrs, content_type="text/html",
                          body=f"<!doctype html><script>location.replace({json.dumps(target)})</script>")
            return
        route.fulfill(response=resp)

    if mode in ("both", "jsapi"):
        ctx.add_init_script(JSAPI_JS.replace("__CK__", config_key).replace("__BEK__", bek))
    ctx.route("**/*", handler)
    return ctx
