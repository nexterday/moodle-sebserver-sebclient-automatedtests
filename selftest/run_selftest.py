"""Runs the whole journey against the fake stack. Usage: python -m selftest.run_selftest [--break no_import]"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from selftest import mock_stack  # noqa: E402


def main() -> int:
    flags = []
    if "--break" in sys.argv:
        flags = [sys.argv[sys.argv.index("--break") + 1]]
    mock_stack.start(break_flags=flags)
    mock_stack.provision_file(ROOT / "state" / "selftest-provision.json")
    os.environ.update({
        # Works in a fresh clone, and own settings cannot change the result.
        "SEBE2E_CONFIG": str(Path(__file__).resolve().parents[1] / "config" / "settings.example.yaml"),
        "SEBE2E_MOODLE__URL": mock_stack.BASE["moodle"],
        "SEBE2E_MOODLE__INTERNAL_URL": "",
        "SEBE2E_SEBSERVER__URL": mock_stack.BASE["seb"],
        "SEBE2E_MOODLE__STATE_FILE": "state/selftest-provision.json",
        "SEBE2E_REPORT__DIR": "reports/selftest",
        "SEBE2E_TIMEOUTS__EXAM_IMPORT_SECONDS": "8",
        "SEBE2E_TIMEOUTS__UI_SECONDS": "10",
        "SEBE2E_TITLE": "SEB Exam Journey - SELFTEST (fake stack)",
    })
    # the mock gives the SEB Server token only to this client
    from sebe2e import cli
    return cli.main(["test"])


if __name__ == "__main__":
    raise SystemExit(main())
