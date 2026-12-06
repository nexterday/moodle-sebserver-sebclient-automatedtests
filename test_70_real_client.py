"""Stages S60/S70: evidence from REAL Safe Exam Browser clients.

The real-client runners (real-client/windows, real-client/macos) write a small JSON
file per run into state/real-client-results/. This test imports the newest ones.
"""
import json

import pytest

from sebe2e.config import ROOT


def _results(settings):
    folder = ROOT / settings.get("real_client.results_dir")
    if not folder.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


@pytest.mark.stage("S70")
def test_real_client_result(ev, settings):
    results = _results(settings)
    if not results:
        pytest.skip("No real-client result files found. See docs/06-real-seb-clients.md.")
    for r in results:
        ev.evidence(f"{r.get('os', '?')} / SEB {r.get('seb_version', '?')}",
                    f"{'OK' if r.get('ok') else 'FAILED'} - {r.get('summary', '')}")
    bad = [r for r in results if not r.get("ok")]
    assert not bad, "; ".join(f"{r.get('os')}: {r.get('summary')}" for r in bad)


@pytest.mark.stage("S60")
def test_sebserver_saw_client(ev, settings):
    results = _results(settings)
    if not results:
        pytest.skip("No real-client result files found. See docs/06-real-seb-clients.md.")
    for r in results:
        ev.evidence(f"{r.get('os', '?')}: SEB Server saw the client", str(r.get("sebserver_connection", "unknown")))
    bad = [r for r in results if r.get("sebserver_connection") is False]
    assert not bad, "SEB Server did not list the real client as connected: " + ", ".join(r.get("os", "?") for r in bad)
