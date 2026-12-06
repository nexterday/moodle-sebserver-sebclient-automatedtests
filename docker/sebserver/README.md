# docker/sebserver

`./run.sh setup` downloads the official SEB Server setup (SafeExamBrowser/seb-server-setup) into `upstream/` (git-ignored) and runs `scripts/make_override.py`, which writes its `.env` and an override file so that SEB Server can reach Moodle under the same address as your browser. Nothing here needs editing by hand.
© 2026 nexterday – MIT.
