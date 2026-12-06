# 02 · Architecture — how the pieces fit

![architecture](images/architecture.svg)

## The three systems
| System | Role | In this kit |
|---|---|---|
| **Moodle 5.x** | Learning platform: courses, quizzes, students. Has the plugin `quizaccess_sebserver` ("SEB Server" section in quiz settings). | Docker container, installed from the official source, plugin added automatically |
| **SEB Server** | Manages exams: pulls quizzes from Moodle, generates the SEB config, pushes the restriction (config key) back to Moodle, monitors clients. | The official demo docker setup |
| **Safe Exam Browser (SEB)** | Locked-down browser on the student's computer. Sends proof of its configuration to Moodle. | Simulated (layer A) and real (layer B) |

## How the proof works (why a simulator is meaningful)
Moodle decides "is this really SEB with the right settings?" from keys:
* **Config Key** — a SHA-256 fingerprint of the SEB settings.
* Real SEB offers the key to pages through its **JavaScript API** (`SafeExamBrowser.security.configKey`) as the standard way and **falls back to HTTP headers** (`X-SafeExamBrowser-ConfigKeyHash`). Both contain `SHA-256(page URL without #fragment + key)` — a different value for every page.
* The simulator in `sebe2e/simbrowser.py` provides **both** (setting `seb_simulation.mode`: `both`, `jsapi`, `headers`), computed per request, plus the SEB user agent. Redirects are re-hashed per hop, like real SEB.
* What a simulator **cannot** prove: that the real application locks the computer. That is layer B ([06](06-real-seb-clients.md)).

## The one URL rule
Browsers, SEB Server and the runner must reach Moodle with **the same address**, otherwise keys and redirects mismatch. The kit uses `PUBLIC_HOST` (default `host.docker.internal`) and maps it inside every container to the host machine.

## Folder map
| Path | What |
|---|---|
| `run.sh`, `run.ps1` | The only commands you need |
| `config/` | settings.yaml (what), selectors.yaml (page elements), hints.yaml (failure explanations) |
| `docker/` | Compose files, Moodle image + provisioning, test-runner image |
| `sebe2e/` | The Python engine: clients, SEB maths, report |
| `tests/` | The journey (pytest) |
| `real-client/` | Real SEB runners |
| `selftest/` | Fake stack + unit tests that prove the kit itself works |
| `reports/` | Results (`latest.html`) |
| `state/` | Generated: tokens, provisioning, real-client results |

## The 21 stages
| Stage | What is checked | System |
|---|---|---|
| S00 | Moodle is reachable | Moodle |
| S01 | SEB Server is reachable | SEB Server |
| S02 | Moodle 5.x with SEB Server plugin installed | Moodle |
| S03 | Moodle web service accepts the SEB Server token | link |
| S10 | Test course, quiz and users exist | Moodle |
| S20 | SEB Server admin can sign in (API) | SEB Server |
| S21 | SEB Server is connected to Moodle | link |
| S22 | Exam template exists | SEB Server |
| S30 | Teacher enables SEB Server in quiz settings (real UI) | Moodle |
| S31 | Exam appears in SEB Server (pull works) | link |
| S32 | Moodle holds the SEB keys (push works) → quiz is locked | link |
| S40 | Student **without** SEB is blocked | Moodle |
| S41 | **Wrong** SEB settings are blocked | SEB client |
| S42 | Config download + SEB start page **auto-logs the student in** | SEB client |
| S43 | Teachers/admins are **not** auto-logged-in | link |
| S50 | Quiz start page shown inside SEB | SEB client |
| S51 | Every page answered (incl. going back keeps answers) | SEB client |
| S52 | Submit all and finish; grade shown and correct | SEB client |
| S53 | Quit-SEB link available | SEB client |
| S60 | SEB Server sees the real client connection | SEB Server |
| S70 | Real SEB completed the exam | SEB client |

**Dependencies:** if a stage fails, stages that need it are reported as *skipped* (not as extra failures), so the **first red stage is the cause**. The map is `REQUIRES` in `sebe2e/journey.py`.
S60/S70 need real-client results and are *skipped* until you provide them.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
