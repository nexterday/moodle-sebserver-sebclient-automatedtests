# Test plan

Tester: ______  Date: ______  Commit: ______  Moodle: ______  SEB Server: ______  System: ______

This plan is for testing the kit itself. How to use it on your exam servers is in the [quick start](01-quickstart.md).

## Setup

- Docker with 8 GB of memory, 20 GB of free disk space, free ports 8000, 8443, 8080, 8090, 3000 and 3306
- Python 3.9 or later for the tests without Docker

```bash
git clone https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests.git seb-e2e
cd seb-e2e
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
```

Always start from a fresh clone. A folder that was used before holds `.env`, `state/` and containers that hide faults of the
setup.

## Test data

`./run.sh setup` creates everything. Passwords are in `.env` and `config/settings.yaml`.

| What | Name | Purpose |
|---|---|---|
| Users in Moodle | `teacher1`, `student1`, `student2`, `admin`, `sebserver_ws` | teacher, students, administrator, account of SEB Server |
| Course | E2E101 | one quiz |
| Quiz | Probeklausur Analysis I | 5 pages, 7 questions: true/false, multiple choice, short answer, numerical, essay |
| SEB Server | Moodle E2E, E2E Template | connection to Moodle, exam template |

## Automatic tests

| What | Command | Passed when |
|---|---|---|
| Keys, SEB files, scripts | `python -m pytest selftest/test_units.py` | no failures |
| Exam against the imitation | `./run.sh selftest` | 20 passed, 1 skipped (S70) |
| Planted fault: exam not imported | `python -m selftest.run_selftest --break no_import` | S31 fails, exit code 1 |
| Planted fault: administrator signed in | `python -m selftest.run_selftest --break admin_login` | S43 fails, exit code 1 |
| Exam on real servers | `./run.sh setup && ./run.sh test` | 20 passed, 1 skipped (S70), exit code 0 |

GitHub runs all of them for every pull request and once a week.

## Short round

- [ ] TP-01 `./run.sh` without a command lists the commands.
- [ ] TP-02 `./run.sh selftest` ends with "20 passed, 0 failed, 1 skipped".
- [ ] TP-03 `./run.sh demo-report` writes two sample reports. Both open in a browser.
- [ ] TP-04 Stop Docker, then `./run.sh setup`: "Docker is installed but not running".
- [ ] TP-05 `./run.sh setup` on a fresh clone ends with "Done. Next: ./run.sh test".
- [ ] TP-06 `./run.sh doctor` reports no problem.
- [ ] TP-07 `./run.sh test` passes, and `reports/latest.html` shows 20 green stages.
- [ ] TP-08 `./run.sh test --until S42` runs 14 stages. `--until S99` lists the stages there are.
- [ ] TP-09 `./run.sh down`, then `./run.sh up` and `./run.sh test`: still green, the data is kept.
- [ ] TP-10 `git status` shows no changes after all of this.

## The exam in detail

Open the report of TP-07 and compare it with the servers. Moodle is at `https://host.docker.internal:8443` (on Linux and
macOS add `127.0.0.1 host.docker.internal` to the hosts file), SEB Server at `http://localhost:8080`.

- [ ] TP-20 S31: SEB Server lists the exam "E2E101 : Probeklausur Analysis I" as running.
- [ ] TP-21 S32: the Browser Exam Key in the evidence is the one in the quiz settings of Moodle.
- [ ] TP-22 S40: sign in as `student1` in Firefox. The quiz page says that Safe Exam Browser is required and has no button to
  start.
- [ ] TP-23 S42: the evidence shows the user id of `student1` in Moodle.
- [ ] TP-24 S51: the attempt in Moodle has seven answered questions, and the answers of page 1 are still there after going
  back.
- [ ] TP-25 S53: the quit link in the evidence and the quit address of the exam configuration in SEB Server are the same.
- [ ] TP-26 S60: the monitoring of SEB Server shows the client as closed.

## Both ways to send the keys

SEB hands its keys to the page and also sends them with every request. A server may only use one of them.

- [ ] TP-30 `SEBE2E_SEB_SIMULATION__MODE=headers`: 20 stages pass.
- [ ] TP-31 `SEBE2E_SEB_SIMULATION__MODE=jsapi`: 20 stages pass. S50 takes a moment longer, because Moodle checks the keys in
  the page and loads it again.

Set the variable in the container:

```bash
docker compose -f docker/compose.yml --env-file .env --profile test run --rm -e SEBE2E_SEB_SIMULATION__MODE=jsapi runner test
```

## Failures on purpose

The kit has to name the first broken stage and must not blame the wrong system.

- [ ] TP-40 `docker stop seb-server`, then test: S01 fails, all later stages are skipped. Start it again and wait a minute.
- [ ] TP-41 `docker stop sebe2e-moodle-moodle-1`: S00 fails.
- [ ] TP-42 Wrong password (`SEBE2E_SEBSERVER__ADMIN_PASSWORD=wrong`): S20 fails with "SEB Server refused the login".
- [ ] TP-43 Switch off the web service of the plugin in Moodle: S03 or S21 fails.
- [ ] TP-44 In SEB Server, deactivate the assessment tool "Moodle E2E": S21 fails and says that it is not activated. SEB
  Server also lets go of the exam. Switching the tool on again is not enough, use `reset` and `setup` afterwards.
- [ ] TP-45 In the quiz settings, turn off the quit button: S53 fails.
- [ ] TP-46 Set `moodle.url` to another name of the same machine: S00 fails and names both addresses.

## Real client

- [ ] TP-50 Windows with SEB 3.x: follow [06](06-real-seb-clients.md). SEB signs `student1` in, the attempt is finished, SEB
  closes with the quit link. The script writes a result file.
- [ ] TP-51 The same on macOS.
- [ ] TP-52 Copy the result file into `state/real-client-results/` and test again: S70 is green and names system and version.
- [ ] TP-53 Change `"ok": true` in the file to `false`: S70 fails.
- [ ] TP-54 While SEB runs, try to switch to another program. SEB has to prevent it.

## Other versions

- [ ] TP-60 `MOODLE_BRANCH=MOODLE_500_STABLE` and `MOODLE_503_STABLE`, each with `reset` and `setup`.
- [ ] TP-61 Your own Moodle with a proper certificate and an empty `moodle.internal_url`.
- [ ] TP-62 Windows with WSL2: `.\run.ps1 setup` and `.\run.ps1 test`.

## Figures

| Kit | Moodle | SEB Server | Passed | Failed | Skipped |
|---|---|---|---|---|---|
| 1.0.0 | 5.0 | 2.2 | 20 | 0 | S70 |
| 1.0.0 | 5.1.10 | 2.2 | 20 | 0 | S70 |
| 1.0.0 | 5.3 | 2.2 | 20 | 0 | S70 |

## Tracing a bug

1. The first red stage in `reports/latest.html`, its error, hint and screenshot. Grey stages only follow from it.
2. `./run.sh selftest`: green means that the fault is in the servers or in the selectors, not in the engine.
3. `./run.sh logs moodle`, `./run.sh logs sebserver` and `state/moodle-setup.log`.
4. `./run.sh discover` shows which paths of SEB Server answer.

| Symptom | Usual cause |
|---|---|
| "unsupported media type" from SEB Server | request without `Content-Type: application/x-www-form-urlencoded` |
| "Quiz not found or web-service user cannot see it" at S32 | the quiz number and the course module number were mixed up |
| No launch link, only a download | SEB Server did not send a configuration yet, or Moodle runs without HTTPS |
| A page is good in Moodle but the test is red | the kit looked too early, or on the wrong page: compare the screenshot |

A bug report needs the stage, its error text, the versions of Moodle, plugin and SEB Server, and the operating system.
