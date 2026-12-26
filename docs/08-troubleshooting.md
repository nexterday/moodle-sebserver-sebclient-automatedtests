# 08 · Troubleshooting — "it broke, now what?"

**Golden rule:** open `reports/latest.html`, find the **"It broke at…"** box, read the hint, then look for the stage below. Fix the *first* red stage; grey ones follow automatically.

## First aid (do these in order)
1. `./run.sh status` — are all services *running/healthy*?
2. `./run.sh doctor` — checks settings and reachability and explains what is wrong.
3. `./run.sh logs moodle` / `./run.sh logs sebserver` — last lines of each system.
4. Run the exam again, only up to the broken stage: `./run.sh test --until S31`.
5. Still stuck: `./run.sh selftest`. If this is green, the **kit is fine** and the problem is in Moodle/SEB Server/their link.

## By symptom
| Symptom | Likely cause | What to do |
|---|---|---|
| `Cannot connect to the Docker daemon` | Docker is not running | Start Docker Desktop, wait for "Running" |
| Setup stops at Moodle, runs > 40 min | Slow download/install | `./run.sh logs moodle`; look at `state/moodle-setup.log`. Re-run `./run.sh setup` (it resumes) |
| Port already in use | Another program on one of the ports | Moodle: change `MOODLE_PORT` / `MOODLE_HTTPS_PORT` in `.env` and the addresses in settings.yaml, then `./run.sh reset` and `./run.sh setup`. 8080, 8090, 3000 and 3306 belong to SEB Server and cannot be changed: stop the other program |
| **S00/S01** red | Service not up or wrong URL | `status`, check `moodle.url` / `sebserver.url`; the same address must work from a browser |
| **S02** red | Plugin missing or incompatible with this Moodle | Check `docker/moodle/entrypoint.sh` output in the setup log; set `SEBSERVER_PLUGIN_REF` to a plugin version that supports your Moodle branch |
| **S03** red | Token invalid / service not enabled | `./run.sh provision` |
| **S20** red | Wrong SEB Server admin or API client | Fix `sebserver.admin_*`, `api_client_*` in settings; defaults fit only the demo setup |
| **S20/S21/S22** "404 / path" | SEB Server API paths differ in your version | `./run.sh discover` → copy working paths into `sebserver.api_paths` |
| **S21** red | SEB Server cannot reach Moodle | Both must use the same address. On Linux hosts check `extra_hosts` (override file written by `scripts/make_override.py`) |
| **S22** red | No template / wrong name | Create it in SEB Server (see [01](01-quickstart.md)) or rename `exam_template_name` |
| **S30** red + "element not found" | Moodle/plugin page differs | Update `config/selectors.yaml` ([04 F](04-customising.md)); view the failure screenshot in the report |
| **S31** red | Exam never arrived in SEB Server | Assessment Tool inactive or wrong token; quiz close date in the past; wait longer (`timeouts.exam_import_seconds`) |
| **S32** red | SEB Server has not pushed the restriction | Exam must be *running* in SEB Server; check the Assessment Tool and Moodle web-service log |
| **S40** red | Quiz *not* blocked without SEB | Restriction not active (see S32) |
| **S41/S42** red | Keys do not match | Mode `headers` vs `jsapi`; see "keys" below |
| **S42** auto-login fails | Moodle runs without HTTPS, or the key in the link was used already | `moodle.url` must start with `https://` and be the wwwroot; look at the failure screenshot |
| **S43** red | An administrator was signed in by the launch link | A security problem: whoever gets such a link controls the site. Report it to the authors of the plugin |
| **S51** red | Unknown question type/layout | Add handling in `sebe2e/ui.py:answer_question` or simplify `course.pages` |
| **S52** red | Submit dialog differs | Update the selectors `quiz_submit_all`, `quiz_submit_confirm`, `quiz_summary_finished` |
| **S53** red | Quit button off in the quiz, or another quit address in the exam configuration | Quiz settings → SEB Server → show the quit button; compare the two addresses in the evidence |
| **S60** red | SEB Server lost the client | `./run.sh logs sebserver` |
| **S70** skipped | No real-client data | Normal; see [06](06-real-seb-clients.md) |
| Report shows secrets? | Masked automatically | If you add new fields, mask them in `sebe2e/report.py` |

## Keys (config key) in one minute
Moodle compares the key of the browser with the one SEB Server pushed. With SEB Server this is the Browser Exam Key. If S41/S42 fail: (1) is S32 green (keys present)? (2) does the config SEB Server generated differ from the one the student downloads (re-save the exam in SEB Server)? (3) does the page URL differ (http vs https, host name, port)? The hash includes the **exact URL**.

## SEB Server compose not found
`scripts/make_override.py` could not find the SEB Server docker-compose file. Delete `docker/sebserver/upstream`, run `./run.sh setup` again; if the upstream repository changed its layout, check `docker/sebserver/upstream` for the compose file and adjust the paths in `scripts/make_override.py` / `run.sh` (`seb_compose`).

## Start from scratch
`./run.sh reset` (deletes all test data!) then `./run.sh setup`.

## Asking for help
Send: the `report.html`, `reports/service-logs/*.log`, and `state/moodle-setup.log`. Passwords are masked in the report.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
