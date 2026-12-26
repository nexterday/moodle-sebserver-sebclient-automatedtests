#!/usr/bin/env python3
"""Prepare the official SEB Server demo setup so the test kit can use it.

What it does (idempotent):
  1. writes <upstream>/.env  (passwords, public host name, version)
  2. writes <upstream>/docker-compose.e2e.override.yml which gives the web
     service of SEB Server the name host.docker.internal -> host gateway, so SEB
     Server can reach Moodle on the same URL that your browser uses, and which
     asks for the amd64 images: there are no others, so a Mac with an Apple chip
     or an ARM server has to emulate them.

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
# The services were renamed between versions 2 and 3, so look for the image and not for the name.
m = re.search(r"^ {2}([\w.-]+):\s*\n(?:(?! {2}\S).*\n)*? {4}image:\s*[\"']?[\w-]+/seb-server:", text, re.M)
if not m:
    sys.exit(f"No service with an image .../seb-server in {compose}. See docs/08-troubleshooting.md#seb-server-compose-not-found")
service = m.group(1)
envfile = compose.parent / ".env"
envfile.write_text(f"SEBSERVER_PWD={pwd}\nEXTERNAL_DNS_NAME={host}\n"
                   # The setup of 2.2 has a name for browsers and one for servers.
                   f"CLIENT_EXTERNAL_DNS_NAME={host}\nSERVER_EXTERNAL_DNS_NAME={host}\nDB_VOLUME_NAME=sebe2e-seb-db\n"
                   f"SEBSERVER_VERSION={ver}\nSEBSERVER_NAME=seb-server\n")
others = [s for s in re.findall(r"^ {2}([\w.-]+):\s*\n(?:(?! {2}\S).*\n)*? {4}image:\s*[\"']?[\w-]+/seb-", text, re.M) if s != service]
override = compose.parent / "docker-compose.e2e.override.yml"
override.write_text(f"services:\n  {service}:\n    platform: linux/amd64\n    extra_hosts:\n      - \"host.docker.internal:host-gateway\"\n"
                    + "".join(f"  {s}:\n    platform: linux/amd64\n" for s in others))
print(f"compose file : {compose}\nservice      : {service}\n.env         : {envfile}\noverride     : {override}")
