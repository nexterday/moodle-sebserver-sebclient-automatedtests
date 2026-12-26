"""Fast unit tests of the kit's own helpers: python -m pytest selftest/test_units.py"""
import gzip
import hashlib
import plistlib
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sebe2e.clients import mask  # noqa: E402
from sebe2e.sebcrypto import config_key, parse_seb_plist, request_hash, seb_json  # noqa: E402


def test_request_hash_strips_fragment():
    assert request_hash("http://a/x#frag", "ab") == hashlib.sha256(b"http://a/xab").hexdigest()


def test_config_key_ignores_key_order_and_case_of_sorting():
    a = {"b": 1, "a": True, "originatorVersion": "x"}
    b = {"a": True, "originatorVersion": "y", "b": 1}
    assert config_key(a) == config_key(b)     # originatorVersion is not part of the key


def test_config_key_changes_with_value():
    assert config_key({"a": 1}) != config_key({"a": 2})


def test_seb_json_is_compact_and_sorted():
    assert seb_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'


PLAIN = plistlib.dumps({"sebServerURL": "http://a"})


@pytest.mark.parametrize("data", [PLAIN, gzip.compress(PLAIN), b"plnd" + gzip.compress(PLAIN),
                                  gzip.compress(b"plnd" + gzip.compress(PLAIN))])
def test_every_unencrypted_form_of_a_seb_file_is_read(data):
    # SEB Server sends the last form, Moodle's own configuration the first.
    assert parse_seb_plist(data) == {"sebServerURL": "http://a"}


def test_encrypted_seb_file_is_explained():
    with pytest.raises(ValueError, match="encrypted"):
        parse_seb_plist(gzip.compress(b"pswd" + b"xyz"))


def test_mask_hides_keys_of_launch_links():
    assert "8266a57" not in mask("sebs://moodle/sebclientautologin.php?id=2&key=8266a57&urltogo=x")


SETUP_22 = """services:
  mariadb:
    image: mariadb:10.5
    ports:
      - 3306:3306

  seb-server:
    container_name: seb-server
    image: anhefti/seb-server:v2.2-latest
    ports:
      - 8080:8080

  sps-webservice:
    image: "anhefti/seb-sps-webservice:v1.1"
"""


def test_override_finds_seb_server_by_its_image(tmp_path):
    demo = tmp_path / "docker" / "demo"
    demo.mkdir(parents=True)
    (demo / "docker-compose.yml").write_text(SETUP_22)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_override.py"), str(tmp_path), "exam.test", "pw", "v3"], check=True)
    override = (demo / "docker-compose.e2e.override.yml").read_text()
    assert "  seb-server:\n    platform: linux/amd64\n    extra_hosts:" in override
    assert "  sps-webservice:\n    platform: linux/amd64\n" in override
    assert "mariadb" not in override
    assert "SERVER_EXTERNAL_DNS_NAME=exam.test" in (demo / ".env").read_text()


def test_override_without_seb_server_stops(tmp_path):
    (tmp_path / "docker-compose.yml").write_text("services:\n  web:\n    image: nginx\n")
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_override.py"), str(tmp_path), "a", "b", "c"], capture_output=True, text=True)
    assert done.returncode and "No service" in done.stderr
