# SEB Exam Journey

Automatic tests for exams that use Moodle, SEB Server and Safe Exam Browser.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.svg"><img src="docs/images/overview-light.svg" width="100%" alt="A secure exam cannot start. Without the kit, the fault can be in Moodle, in SEB Server, or in Safe Exam Browser. With the kit, a row of 21 stages shows nine that passed and the first that failed: the exam did not arrive in SEB Server. The others were skipped."></picture>

A secure online exam often depends on three systems: Moodle holds the quiz, Safe Exam Browser (SEB) locks the computer, and SEB Server
connects the two. If one link fails, students cannot start their exam. This kit takes a test exam as a student would. It then reports which
step failed, in which system, and what usually helps.

It is not a plugin. It is a folder with a script that runs on your own computer, in Docker. It brings its own Moodle and SEB Server for testing.
Nobody needs to install SEB, except for the last case below.

**Use the kit on test systems only.** The passwords in `.env.example` are public. The tests change quiz settings and create attempts.

## What happens when ...

Four cases. The row of 21 blocks is always the same exam, one block for each stage: filled is passed, tall and red is failed, empty is
skipped, and dotted is not reached yet.

### ... you start a test?

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/scene-run-dark.svg"><img src="docs/images/scene-run-light.svg" width="100%" alt="Three steps. The kit acts as the teacher and switches on SEB Server for a quiz. It acts as the student, with a simulated SEB, and takes the exam. It writes a report: 20 stages passed, none failed, one skipped."></picture>

**You:** type one command and wait one to three minutes. The skipped stage needs a real SEB. More: [all 21
stages](docs/02-architecture.md#the-21-stages).

### ... one of the systems is set up wrongly?

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/scene-break-dark.svg"><img src="docs/images/scene-break-light.svg" width="100%" alt="Three steps. The exam does not arrive in SEB Server, and this stage fails. The later stages are skipped, because they need it. The report names the place, between Moodle and SEB Server, and says what to check."></picture>

**You:** repair the first failed stage and test again. The skipped ones follow by themselves. More: [how to read the
report](docs/07-reading-the-report.md), [help for each stage](docs/08-troubleshooting.md#by-symptom).

### ... somebody tries to get in without SEB?

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/scene-door-dark.svg"><img src="docs/images/scene-door-light.svg" width="100%" alt="Three steps. A normal browser tries to open the locked quiz and is refused. A browser that sends wrong SEB settings is refused too. The simulated SEB with the right settings is let in."></picture>

**You:** nothing to do, every test tries all three. A quiz that lets everybody in counts as a fault. More: [how the proof
works](docs/02-architecture.md#how-the-proof-works-why-a-simulator-is-meaningful).

### ... you want to try the real SEB?

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/scene-real-dark.svg"><img src="docs/images/scene-real-light.svg" width="100%" alt="Three steps. A person starts a script on a Windows or macOS computer. The person writes the exam in the real SEB, which locks the computer, while the script checks Moodle. The result is copied into the kit, and the last stage of the report is no longer skipped."></picture>

**A person:** installs SEB on a Windows or macOS computer and takes the exam there, in about three minutes. More: [Windows and
macOS](docs/06-real-seb-clients.md).

## What it cannot show

- **The simulation behaves like SEB towards the servers. It cannot show that a computer is really locked.** Only the last case can.
- It tests one exam with one student at a time, not the load of a full room.

## Evidence

Version 1.0.0 passed 20 of 21 stages on real servers, each with Moodle 5.0, 5.1 and 5.3 and SEB Server 2.2. The remaining stage needs a
real SEB. The kit also found both faults that were planted on purpose.

Not tested: SEB itself on Windows and macOS, Windows with WSL2, and servers of an institution. The [test plan](docs/TEST_PLAN.md) describes
how to test the kit.

## Set it up

You need Docker, 8 GB of memory and 20 GB of free disk space. The first setup takes 15 to 30 minutes.

1. Get the kit and let it build the test systems:

   ```bash
   git clone \
     https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests.git seb-e2e
   cd seb-e2e
   ./run.sh setup
   ```

2. Run the test with `./run.sh test`.
3. Open `reports/latest.html`.

`./run.sh selftest` tries the kit without Docker, against a small imitation of both servers.

## Read more

The guides need no programming experience.

| You want to | Page |
|:--|:--|
| Begin | [First steps](docs/01-quickstart.md), [glossary](docs/09-glossary.md) |
| Solve a problem | [Troubleshooting](docs/08-troubleshooting.md) |
| Test servers you already have | [Configuration](docs/03-configuration.md#point-it-at-existing-servers) |
| Adapt the kit | [Courses and versions](docs/04-customising.md), [own tests](docs/05-adding-tests.md) |
| Test the kit itself | [Test plan](docs/TEST_PLAN.md) |

Further reading: [changes](CHANGELOG.md), [contributing](CONTRIBUTING.md), [security policy](SECURITY.md).

## Colophon

| Checks on `main` | Version | Moodle | Licence |
|:--|:--|:--|:--|
| [![Result of the latest checks](https://img.shields.io/github/actions/workflow/status/nexterday/moodle-sebserver-sebclient-automatedtests/ci.yml?branch=main&style=flat-square&label=&color=57534c)](https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests/actions/workflows/ci.yml) | 1.0.0 | 5.0 to 5.3 | [MIT](LICENSE) |

Third-party components: [NOTICE.md](NOTICE.md). Moodle, SEB Server and Safe Exam Browser belong to their owners; this project is independent
of them.

Copyright 2026 [Nexterday](https://github.com/nexterday). Use at your own risk.
