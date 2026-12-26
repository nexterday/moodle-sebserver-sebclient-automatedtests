<img src="docs/images/hero.svg" alt="SEB Exam Journey: end-to-end tests for Moodle, SEB Server and Safe Exam Browser" width="100%">

# SEB Exam Journey

End-to-end tests for an exam that runs through three systems: Moodle, SEB Server and Safe Exam Browser (SEB).

[![CI](https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests/actions/workflows/ci.yml/badge.svg)](https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests/actions/workflows/ci.yml) ![License](https://img.shields.io/badge/license-MIT-blue)

If one link between the three systems breaks, students are locked out in the middle of an exam. This kit takes the exam as a student would and says at which of 21 stages it broke, in which system, and what usually helps.

- `./run.sh setup` builds Moodle, the SEB Server plugin and SEB Server on your computer with Docker, including course, quiz, users and exam template.
- `./run.sh test` runs the exam and writes one HTML file with steps, evidence, screenshots and logs.
- It also runs against test servers you already have.

The guides are written for people without programming experience.

## What is tested

<img src="docs/images/journey.svg" alt="The seven phases of the exam" width="100%">

1. A teacher switches on SEB Server in the quiz settings. The exam appears in SEB Server, and SEB Server locks the quiz.
2. A normal browser and a client with a wrong key cannot start the quiz.
3. The student opens the launch link of the quiz. SEB signs them in without a password; for site administrators it does not.
4. The student answers every page, goes back and forth, submits, and gets the link that closes SEB.
5. SEB Server lists the client while the exam runs and marks it as closed afterwards.

All stages: [docs/02-architecture.md](docs/02-architecture.md#the-21-stages).

<img src="docs/images/report-sample-passed.png" alt="Report of a run in which all automatic stages passed" width="100%">

## Simulated and real SEB

| | Simulated SEB | Real SEB |
|---|---|---|
| What it is | A browser that does what SEB does towards the servers: handshake with SEB Server, exam configuration, keys in the page and in every request | SEB on a Windows or macOS computer |
| How it runs | Automatically, in Docker | A person takes the exam, a script checks Moodle and SEB Server |
| What it proves | Moodle, plugin and SEB Server work together | Also that SEB locks the computer |

## Quick start

You need Docker, 8 GB of memory and 20 GB of free disk space.

```bash
git clone https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests.git seb-e2e
cd seb-e2e
./run.sh setup
./run.sh test
```

Then open `reports/latest.html`. The first setup takes 15 to 30 minutes, depending on the network. Every step is explained in [docs/01-quickstart.md](docs/01-quickstart.md).

`./run.sh selftest` tries the kit against a small imitation of both servers, without Docker.

Use it for test systems only. The passwords in `.env.example` are public, and the tests change quiz settings and create attempts.

## Documentation

| Guide | Content |
|---|---|
| [01 Quick start](docs/01-quickstart.md) | First installation, step by step |
| [02 Architecture](docs/02-architecture.md) | How the pieces fit, all stages |
| [03 Configuration](docs/03-configuration.md) | Every setting |
| [04 Customising](docs/04-customising.md) | Course, users, questions, versions |
| [05 Adding tests](docs/05-adding-tests.md) | Own checks |
| [06 Real SEB clients](docs/06-real-seb-clients.md) | Windows and macOS |
| [07 Reading the report](docs/07-reading-the-report.md) | What each part means |
| [08 Troubleshooting](docs/08-troubleshooting.md) | What to do when a stage fails |
| [09 Glossary](docs/09-glossary.md) | Terms |
| [Test plan](docs/TEST_PLAN.md) | How to test the kit itself |

## Quality

| What | How much (version 1.0.0) |
|---|---|
| Whole exam on real servers | 20 of 21 stages passed, each with Moodle 5.0, 5.1 and 5.3 and SEB Server 2.2 |
| Whole exam against the imitation | 20 of 21 stages passed |
| Planted faults that the kit has to find | 2 of 2 |
| Tests of keys, SEB files and scripts | 12 |

The stage that was left out needs a real client. Not tested: Safe Exam Browser itself on Windows and macOS, Windows with WSL2, and servers of an institution. These numbers do not replace a trial on your own servers. The [test plan](docs/TEST_PLAN.md) says how to repeat the tests.

## Licence

MIT, see [LICENSE](LICENSE). Third-party components: [NOTICE.md](NOTICE.md). Moodle, SEB Server and Safe Exam Browser belong to their owners; this project is independent of them. Use at your own risk.
