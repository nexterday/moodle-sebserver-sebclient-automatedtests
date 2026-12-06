#!/usr/bin/env python3
"""Prepare the official SEB Server demo setup so the test kit can use it.

What it does (idempotent):
  1. writes <upstream>/.env  (passwords, public host name, version)
  2. writes <upstream>/docker-compose.e2e.override.yml which gives the
     'seb-server' container the name host.docker.internal -> host gateway, so SEB
     Server can reach Moodle on the same URL that your browser uses.

Usage: python3 scripts/make_override.py <upstream_dir> <public_host> <seb_pwd> <seb_version>
Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
"""
import re
import sys
from pathlib import Path

up, host, pwd, ver = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
compose = next((p for p in [up / "docker" / "demo" / "docker-compose.yml", up / "docker" / "demo" / "compose.yml",
                            up / "docker-compose.yml"] if p.exists()), None)
if not compose:
    sys.exit(f"Could not find the SEB Server docker-compose.yml below {up}. See docs/08-troubleshooting.md#seb-server-compose-not-found")
text = compose.read_text()
m = re.search(r"^\s{2}([\w.-]+):\s*\n(?:(?!^\s{2}\S).*\n)*?\s+container_name:\s*seb-server\b", text, re.M)
service = m.group(1) if m else "seb-server"
envfile = compose.parent / ".env"
envfile.write_text(f"SEBSERVER_PWD={pwd}\nEXTERNAL_DNS_NAME={host}\nDB_VOLUME_NAME=sebe2e-seb-db\n"
                   f"SEBSERVER_VERSION={ver}\nSEBSERVER_NAME=seb-server\n")
override = compose.parent / "docker-compose.e2e.override.yml"
override.write_text(f"services:\n  {service}:\n    extra_hosts:\n      - \"host.docker.internal:host-gateway\"\n")
print(f"compose file : {compose}\nservice      : {service}\n.env         : {envfile}\noverride     : {override}")
