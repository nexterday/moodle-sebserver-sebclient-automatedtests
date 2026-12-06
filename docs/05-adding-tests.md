# 05 · Adding tests

A test is a small Python function. Copy a similar one and change it.

## Anatomy
```python
import pytest

@pytest.mark.stage("S53")                 # which stage of the journey it belongs to
def test_my_check(ev, moodle, settings, shared):
    with ev.step("Open the dashboard"):    # a named step shown in the report
        r = moodle.get("/my/")
        ev.evidence("HTTP status", r.status_code)   # a fact shown in the report
    assert r.status_code == 200, "Dashboard did not load"   # plain-language message!
```
| Fixture | Gives you |
|---|---|
| `ev` | `step()`, `evidence()`, `log()`, `watch(page)` (records browser console/network errors) |
| `moodle` | `.get()`, `.ws(function, **params)`, `.user_token()` |
| `sebserver` | `.get(path_or_key)`, `.find_by_name()`, `.wait_for_exam()` |
| `settings` | `settings.get("a.b", default)` |
| `ms` | Moodle/Playwright page helpers (login) |
| `pw_browser` | a Chromium browser |
| `shared` | dict to pass things between stages (e.g. the SEB page) |

## Add a new stage (appears as its own card in the report)
1. `sebe2e/journey.py`: add `Stage("S44", "Title in plain words", "moodle")` to `JOURNEY` in the right position; add dependencies in `REQUIRES`.
2. Write the test in `tests/` with `@pytest.mark.stage("S44")`.
3. Optional: a hint for it in `config/hints.yaml`.

## A test as a simulated SEB student
See `tests/test_40_student_flow.py`: `new_seb_context(pw_browser, suffix, config_key, mode="both")` returns a browser context that behaves like SEB.

## Running without Docker
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
python -m sebe2e.cli test -k S42        # use settings.yaml URLs reachable from your machine, e.g. http://localhost:8000
```

## Check the kit itself
`./run.sh selftest` (fake stack) and `python -m pytest selftest/test_units.py`. Add a deliberate-failure flag in `selftest/mock_stack.py` (`--break no_import` is an example) to prove a new check can fail.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
