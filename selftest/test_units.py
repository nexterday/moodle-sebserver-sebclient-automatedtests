"""Fast unit tests of the kit's own helpers: python -m pytest selftest/test_units.py"""
import hashlib, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sebe2e.sebcrypto import config_key, request_hash, seb_json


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
