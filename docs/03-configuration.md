# 03 · Configuration — every setting explained

Three files, three purposes. Edit with any text editor (Notepad is fine). **YAML rule:** indentation uses spaces, never tabs; keep the `key: value` shape.

| File | Controls |
|---|---|
| `.env` | Ports, passwords of the *built-in* servers, versions |
| `config/settings.yaml` | What is tested: URLs, accounts, course, quiz pages, timeouts |
| `config/selectors.yaml` | How tests find buttons on Moodle pages |
| `config/hints.yaml` | Plain-language explanations shown in the report |

## .env
| Key | Default | Meaning |
|---|---|---|
| PUBLIC_HOST | host.docker.internal | The address everyone uses for Moodle/SEB Server. On a real server use its DNS name. |
| MOODLE_PORT / SEBSERVER_PORT | 8000 / 8080 | Ports on your machine |
| MOODLE_BRANCH | MOODLE_501_STABLE | Moodle version (git branch). Change to e.g. MOODLE_500_STABLE |
| SEBSERVER_PLUGIN_REPO / _REF | ethz-let plugin / main | Which plugin source and version |
| SEBSERVER_VERSION | latest | SEB Server image tag |
| *_PASSWORD | see file | Passwords of the test accounts. Change if the machine is reachable by others |

## settings.yaml
| Section.key | Meaning |
|---|---|
| title | Report title |
| moodle.url / admin_user / admin_password | Where Moodle is, admin login |
| moodle.state_file | Provisioning output (tokens). Leave |
| sebserver.url / admin_user / admin_password | SEB Server and admin login |
| sebserver.api_client_id / secret | OAuth client SEB Server's GUI uses for the admin API |
| sebserver.api_paths.* | **Override** API paths if your SEB Server version differs (see `discover`). Keys: token, lms_setup, exam, exam_template, info, and optionally client_connections (a path containing `{exam_id}`, used by the real-client check) |
| sebserver.assessment_tool_name / exam_template_name | Names the tests look for |
| users.* | Teacher, students, shared password |
| course.* | Course name, quiz name, **pages** (list of question types per page), expected grade max |
| seb_simulation.enabled | Turn the simulated client on/off |
| seb_simulation.mode | both / jsapi / headers (see [02](02-architecture.md#how-the-proof-works-why-a-simulator-is-meaningful)) |
| seb_simulation.user_agent_suffix | Marker appended to the browser identity |
| seb_simulation.browser_exam_key | Optional BEK; empty = Config Key only |
| seb_simulation.expect_quit_link | Must the finished page offer "Exit SEB"? |
| real_client.results_dir | Where real-client results are read from |
| timeouts.* | Waiting times. Slow machine? raise them |
| browser.headless / slow_mo_ms | false = you SEE the browser (needs a display; use on your own computer, not in Docker) |
| report.dir | Report folder |

### Override without editing files
Environment variable `SEBE2E_<SECTION>__<KEY>` beats the file: `SEBE2E_TIMEOUTS__UI_SECONDS=60 ./run.sh test`.

## Point it at existing servers
1. Put your URLs and admin logins into `config/settings.yaml` (`moodle.url`, `sebserver.url`, …).
2. In your Moodle you need: the plugin installed, the SEB Server web service + token, a test course/quiz, teacher + student accounts. Easiest: let `provision.php` logic guide you — see `docker/moodle/provision.php` — and write the result into `state/moodle-provision.json` (format: `webservice.token`, `quiz.id`, `quiz.cmid`, `quiz.pages`).
3. Run `./run.sh doctor`, then `./run.sh test` (skip `./run.sh setup`).
> ⚠️ Never run against a production Moodle: the tests create attempts and change quiz settings.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
