<div align="center">

<img src="docs/images/hero.svg" alt="SEB Exam Journey - automated end-to-end testing for Moodle, SEB Server and Safe Exam Browser" width="100%">

# 🛡️ SEB Exam Journey

### Know — in one command — whether your whole exam chain works.
**Moodle 5.x ⇄ SEB Server ⇄ Safe Exam Browser (Windows & macOS)**

![License](https://img.shields.io/badge/license-MIT-blue) ![Moodle](https://img.shields.io/badge/Moodle-5.x-f98012) ![SEB Server](https://img.shields.io/badge/SEB%20Server-latest-3b82f6) ![Playwright](https://img.shields.io/badge/Playwright-Python-2ead33) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ed) ![Made by](https://img.shields.io/badge/by-@nexterday-8b5cf6)

</div>

---

## ✨ Why you will love it

Exams run on **three separate systems** that must agree perfectly. If any link breaks, a student is locked out in the middle of an exam. This kit plays the **entire exam, like a real student**, again and again — and when something breaks it tells you **which system, which step, and what to do about it**, in plain language.

| | |
|---|---|
| 🚀 **One command** | `./run.sh setup` builds Moodle + SEB Server from scratch; `./run.sh test` runs the exam. |
| 🧭 **Pinpoints failures** | 21 numbered stages. The report names the first broken stage and the system at fault. |
| 📊 **Fancy HTML report** | A single file: dashboard, timeline, screenshots, logs, trend over time. Mail it to anyone. |
| 🧑‍🏫 **Made for non-IT people** | Step-by-step docs with screenshots. No developer needed to run, change or fix it. |
| 🖥️ **Real clients too** | A semi-automatic runner proves it on real Windows and macOS computers. |
| 🔧 **Customisable** | Change the course, users, questions, URLs, passwords, even what counts as a pass — in one YAML file. |

## 📸 What you get

<img src="docs/images/report-sample-passed.png" alt="Report: everything passed" width="100%">

<details><summary><b>…and when something breaks (click)</b></summary>

<img src="docs/images/report-sample-failed.png" alt="Report: a failed run with where-it-broke callout" width="100%">

The red **"It broke at S31 · Exam appears in SEB Server"** box says *what failed, in which system, what it probably means*, and jumps to screenshot and logs.

</details>

## 🗺️ What is tested

<img src="docs/images/journey.svg" alt="The 7 phases of the exam journey" width="100%">

The test does exactly what you described:

1. A teacher enables **SEB Server** in the quiz settings → Moodle ⇄ SEB Server exchange data over REST → the exam is **locked** by SEB Server.
2. A student logs in to Moodle, opens the quiz and **launches SEB**, which **logs them in automatically** (teachers / admins are *not* auto-logged-in).
3. The quiz shows **inside SEB**; the student answers **every page**, **submits**, and finishes by quitting SEB.
4. Along the way: *without* SEB the quiz is blocked; with a *wrong* key it is blocked; the grade is correct.

The full list is in [docs/02-architecture.md](docs/02-architecture.md#the-21-stages).

## 🏗️ How this setup is made — the 4 design choices

These four decisions shape everything. Each is explained in plain words, with the alternative and why it was not chosen.

| # | Decision | What we chose | What it means for you |
|---|---|---|---|
| 1 | **SEB client** | **Both layers** | **Layer A** – a *simulated* SEB inside Docker: a real browser that sends exactly what SEB sends (the SEB user agent, the **JavaScript API** `SafeExamBrowser.security` which real SEB uses as standard, and the Config-Key request headers as fallback). Runs anywhere, fully automatic, perfect for every-night testing. **Layer B** – a *real* SEB on Windows / macOS, checked semi-automatically (you click like a student; the script verifies Moodle and SEB Server). Needed because only a real SEB proves the lock-down itself. |
| 2 | **Framework** | **Playwright + Python** (pytest, HTML reports, Docker Compose) | One tool drives browsers *and* calls the REST APIs. Python is easy to read and extend. Docker Compose makes the setup identical on every computer. |
| 3 | **Environment** | **Create from scratch** | Docker Compose starts Moodle 5.x, SEB Server and their databases, installs the SEB Server plugin and creates the test course, quiz and users **automatically**. It can also be pointed at your existing servers instead (see [docs/03](docs/03-configuration.md)). |
| 4 | **Reports** | **Self-contained HTML** | One file with the dashboard, a step timeline, per-system status (Moodle / SEB Server / SEB client), screenshots, logs and plain-language failure hints. |

<img src="docs/images/architecture.svg" alt="Architecture" width="100%">

## ⚡ Quick start (the short version)

```bash
git clone <this repository> && cd seb-e2e
./run.sh setup        # 15-30 min the first time: downloads and installs everything
./run.sh test         # runs the whole exam journey
open reports/latest.html     # (Windows: start reports\latest.html)
```

Never used a terminal? Follow **[docs/01-quickstart.md](docs/01-quickstart.md)** — every click explained.
Want to see the kit work *without* installing Moodle? `./run.sh selftest` runs it against a built-in fake stack in ~15 seconds.

## 📚 Documentation

| Guide | For |
|---|---|
| [01 Quick start](docs/01-quickstart.md) | First installation, step by step |
| [02 Architecture](docs/02-architecture.md) | How the pieces fit, the 21 stages |
| [03 Configuration](docs/03-configuration.md) | Every setting explained |
| [04 Customising](docs/04-customising.md) | Change the course, users, questions, timeouts |
| [05 Adding tests](docs/05-adding-tests.md) | Add your own checks |
| [06 Real SEB clients](docs/06-real-seb-clients.md) | Windows / macOS runs |
| [07 Reading the report](docs/07-reading-the-report.md) | What each part means |
| [08 Troubleshooting](docs/08-troubleshooting.md) | "It broke — now what?" |
| [09 Glossary](docs/09-glossary.md) | Plain-language terms |

## ✅ Honest status — read this

What **has** been executed: the self-test (the whole journey against a built-in fake Moodle/SEB Server, including a deliberate break that the report catches), the SEB key maths (Config Key, request hash, JavaScript API), the report generator, and syntax checks of all scripts.
What **has not** been run yet: the real Moodle 5.x and SEB Server containers, the provisioning script, the real plugin's page selectors, SEB Server's admin API paths, and the real-client runner. They are written from the published documentation, and every uncertain value is a **setting** (`config/selectors.yaml`, `sebserver.api_paths`) with a `./run.sh discover` helper and a hint in the report. Expect to adjust a few on the first real run — [docs/08](docs/08-troubleshooting.md) shows how.

## ⚖️ License & credits

© 2026 **[nexterday](https://github.com/nexterday)** — MIT License ([LICENSE](LICENSE)). Third-party components and non-affiliation note: [NOTICE.md](NOTICE.md).
Moodle, SEB Server and Safe Exam Browser belong to their respective owners; this project is independent.

<div align="center"><sub>Built with care by <a href="https://github.com/nexterday">@nexterday</a></sub></div>
