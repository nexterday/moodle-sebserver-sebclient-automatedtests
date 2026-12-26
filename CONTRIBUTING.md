# Contributing

This is a spare-time project, so an answer can take a while.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
python -m pytest selftest/test_units.py
./run.sh selftest
```

The [test plan](docs/TEST_PLAN.md) says how to try the kit on real servers.

- A stage that cannot run is a failure, not a silent skip. Only S70 may be skipped.
- Every new check needs a way to fail: a fault in `selftest/mock_stack.py` that `--break` switches on.
- The imitation in `selftest/` has to answer like the real servers. Look at a real answer before changing it.
- Error texts are read by people who are not programmers. Say what is wrong and where to look.
