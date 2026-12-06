"""Loads config/settings.yaml and lets environment variables override it.

Every value a person may want to change lives in ``config/settings.yaml``.
An environment variable named ``SEBE2E_<SECTION>__<KEY>`` (double underscore
between levels) overrides the file, e.g. ``SEBE2E_MOODLE__URL=http://x:8000``.
A ``.env`` file in the project root is read as well.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent


class ConfigError(Exception):
    """Raised with a message that tells a non-technical person what to fix."""


def _read_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        out[key.strip()] = value.strip().strip('"').strip("'")
    return out


def _coerce(text: str, like: Any) -> Any:
    if isinstance(like, bool):
        return text.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(like, int) and not isinstance(like, bool):
        try:
            return int(text)
        except ValueError as exc:
            raise ConfigError(f"Expected a whole number but got '{text}'.") from exc
    if isinstance(like, float):
        return float(text)
    return text


class Settings:
    """Read-only access to the merged settings with dotted lookups."""

    def __init__(self, data: dict[str, Any], source: Path):
        self._data = data
        self.source = source

    def get(self, dotted: str, default: Any = ...) -> Any:
        node: Any = self._data
        for part in dotted.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            elif default is ...:
                raise ConfigError(
                    f"Setting '{dotted}' is missing in {self.source}. "
                    "Compare your file with config/settings.example.yaml."
                )
            else:
                return default
        return node

    def section(self, dotted: str) -> dict[str, Any]:
        value = self.get(dotted)
        if not isinstance(value, dict):
            raise ConfigError(f"Setting '{dotted}' should be a group of values.")
        return value

    @property
    def raw(self) -> dict[str, Any]:
        return self._data


def _apply_overrides(data: dict[str, Any], env: dict[str, str]) -> None:
    prefix = "SEBE2E_"
    for key, value in env.items():
        if not key.startswith(prefix):
            continue
        path = key[len(prefix):].lower().split("__")
        node = data
        for part in path[:-1]:
            node = node.setdefault(part, {})
        leaf = path[-1]
        node[leaf] = _coerce(value, node.get(leaf, ""))


def load(path: str | os.PathLike | None = None) -> Settings:
    cfg_path = Path(path or os.environ.get("SEBE2E_CONFIG") or ROOT / "config" / "settings.yaml")
    if not cfg_path.exists():
        example = ROOT / "config" / "settings.example.yaml"
        raise ConfigError(
            f"Settings file not found: {cfg_path}\n"
            f"Create it by copying the example:  cp {example} {cfg_path}"
        )
    try:
        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(
            f"{cfg_path} is not valid YAML. Check indentation (use spaces, not tabs).\n{exc}"
        ) from exc
    env = {**_read_dotenv(ROOT / ".env"), **os.environ}
    _apply_overrides(data, env)
    return Settings(data, cfg_path)
