#!/usr/bin/env bash
# Real SEB check on macOS.  Run:  ./real-client/macos/run-real-client.sh
# Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
set -euo pipefail
cd "$(dirname "$0")/../.."
command -v python3 >/dev/null || { echo "Python 3 is missing. Install from https://www.python.org/downloads/"; exit 1; }
[ -d .venv-real ] || python3 -m venv .venv-real
.venv-real/bin/pip install --quiet requests pyyaml
.venv-real/bin/python real-client/real_client_check.py "$@"
