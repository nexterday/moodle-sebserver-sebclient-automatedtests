# SEB Exam Journey

Automatic tests for exams that use Moodle, SEB Server and Safe Exam Browser.

A secure online exam often depends on three systems: Moodle holds the quiz, Safe Exam Browser (SEB) locks the computer, and SEB Server
connects the two. If one link fails, students cannot start their exam. This kit takes a test exam as a student would. It then reports which
step failed, in which system, and what usually helps.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/figure-1-dark.svg"><img src="docs/images/figure-1-light.svg" width="100%" alt="Figure 1. A row of 21 blocks, one for each stage. Ten stages have passed, the next one has failed, and the other ten are skipped. The failed stage is S32, SEB keys are missing in Moodle. The fault lies between SEB Server and Moodle."></picture>

*Figure 1. Example. The exam is tested in 21 stages, and the first failed stage points to the cause.*

## Method

1. A teacher switches on SEB Server for a quiz, and the quiz is locked.
2. A normal browser and a browser with wrong settings are refused.
3. A student opens the quiz with SEB and is signed in without a password.
4. The student answers all questions and submits.
5. SEB Server shows the student as active, and as closed afterwards.

The result is one page with steps, screenshots and logs. A stage that depends on a failed one is skipped, not counted as another failure.
[All 21 stages](docs/02-architecture.md#the-21-stages) are listed in the guide. Another page shows [how to read the report](docs/07-reading-the-report.md).

## Scope

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/table-scope-dark.svg"><img src="docs/images/table-scope-light.svg" width="100%" alt="Two ways to test. The simulated SEB is run by the kit, in Docker, and shows that the three systems work together. The real SEB is run by a person on Windows or macOS and shows that the computer is locked as well."></picture>

The simulation behaves like SEB towards the servers. It cannot show that a computer is really locked.

**Use the kit on test systems only.** The passwords in `.env.example` are public. The tests change quiz settings and create attempts.

## Evidence

Version 1.0.0 passed 20 of 21 stages on real servers, each with Moodle 5.0, 5.1 and 5.3 and SEB Server 2.2. The remaining stage needs a
real SEB. The kit also found both faults that were planted on purpose.

Not tested: SEB itself on Windows and macOS, Windows with WSL2, and servers of an institution. The [test plan](docs/TEST_PLAN.md) describes
how to test the kit.

## Operation

You need Docker, 8 GB of memory and 20 GB of free disk space. The first setup takes 15 to 30 minutes.

```bash
git clone \
  https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests.git seb-e2e
cd seb-e2e
./run.sh setup
./run.sh test
```

Then open `reports/latest.html`. The kit can also test [servers you already have](docs/03-configuration.md). `./run.sh selftest` tries it
without Docker, against a small imitation of both servers.

The guides need no programming experience:

| Task | Guide |
|:--|:--|
| Begin | [First steps](docs/01-quickstart.md), [glossary](docs/09-glossary.md) |
| Solve a problem | [Troubleshooting](docs/08-troubleshooting.md) |
| Adapt the kit | [Courses and versions](docs/04-customising.md), [own tests](docs/05-adding-tests.md) |
| Use a real SEB | [Windows and macOS](docs/06-real-seb-clients.md) |

Further reading: [changes](CHANGELOG.md), [contributing](CONTRIBUTING.md), [security policy](SECURITY.md).

## Colophon

| Checks on `main` | Version | Moodle | Licence |
|:--|:--|:--|:--|
| [![Result of the latest checks](https://img.shields.io/github/actions/workflow/status/nexterday/moodle-sebserver-sebclient-automatedtests/ci.yml?branch=main&style=flat-square&label=&color=57534c)](https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests/actions/workflows/ci.yml) | 1.0.0 | 5.0 to 5.3 | [MIT](LICENSE) |

Third-party components: [NOTICE.md](NOTICE.md). Moodle, SEB Server and Safe Exam Browser belong to their owners; this project is independent
of them.

Copyright 2026 [Nexterday](https://github.com/nexterday). Use at your own risk.
