"""Safe Exam Browser keys, implemented from the public specification.

Spec: https://www.safeexambrowser.org/developer/seb-config-key.html

Only the standard library is used so that the algorithm can be unit tested
without any other dependency.
"""
from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import json
import plistlib
from typing import Any
from urllib.parse import urldefrag, urljoin


def _sort_key(name: str) -> tuple[str, str]:
    # "culture-invariant, case-insensitive". For keys that differ only by case
    # the spec's example puts `allowWlan` before `allowWLAN`, i.e. the
    # lower-case letter comes first, which swapcase() reproduces.
    return (name.lower(), name.swapcase())


def _normalise(value: Any) -> Any:
    """Converts plist values into JSON values following the SEB rules."""
    if isinstance(value, dict):
        items = {k: _normalise(v) for k, v in value.items()}
        # Empty dictionaries are removed (also nested ones that become empty).
        items = {k: v for k, v in items.items() if not (isinstance(v, dict) and not v)}
        return {k: items[k] for k in sorted(items, key=_sort_key)}
    if isinstance(value, list):
        return [_normalise(v) for v in value]
    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, _dt.datetime):
        return value.replace(tzinfo=None).isoformat(timespec="seconds") + "Z"
    return value


def seb_json(settings: dict[str, Any]) -> str:
    """The "SEB-JSON" string that is hashed to get the Config Key."""
    data = {k: v for k, v in settings.items() if k != "originatorVersion"}
    normalised = _normalise(data)
    # separators -> no whitespace; ensure_ascii=False + no escaping of '/'.
    return json.dumps(normalised, separators=(",", ":"), ensure_ascii=False)


def config_key(settings: dict[str, Any]) -> str:
    """Config Key: lowercase Base16 SHA-256 of the SEB-JSON string."""
    return hashlib.sha256(seb_json(settings).encode("utf-8")).hexdigest()


def request_hash(url: str, key_hex: str, base: str | None = None) -> str:
    """Value of ``X-SafeExamBrowser-ConfigKeyHash`` (and, with the Browser Exam
    Key, ``X-SafeExamBrowser-RequestHash``) for a request to ``url``."""
    absolute = urljoin(base, url) if base else url
    absolute, _fragment = urldefrag(absolute)
    return hashlib.sha256((absolute + key_hex).encode("utf-8")).hexdigest()


def parse_seb_plist(data: bytes) -> dict[str, Any]:
    """Parses an *unencrypted* ``.seb`` file (XML plist, possibly gzip-less).

    Encrypted/compressed variants (prefix ``pswd``, ``pwcc``, ``plnd``, ...)
    are reported with a clear error, because we cannot decrypt without the
    password.
    """
    import gzip

    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    prefix = data[:4]
    if prefix in {b"pswd", b"pwcc", b"phsh", b"fnlj"}:
        raise ValueError(
            "The SEB configuration file is encrypted (prefix "
            f"'{prefix.decode('ascii', 'replace')}'). The simulator needs an unencrypted "
            "file. In SEB Server, set the exam configuration to be sent without encryption "
            "for the test environment, or use the real-client runner."
        )
    if prefix == b"plnd":  # "plain data" marker used by SEB for unencrypted files
        data = data[4:]
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
    return plistlib.loads(data)
