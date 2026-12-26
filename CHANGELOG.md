# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 1.0.0 - 2026-12-26

First version that ran against a real Moodle and a real SEB Server.

### Added

- The simulated client talks to SEB Server like Safe Exam Browser: handshake, exam configuration, Browser Exam Key, signs of
  life, end of the connection.
- S60 checks that SEB Server lists the client as active and afterwards as closed. It no longer needs a real client.
- Moodle has an HTTPS address, because the plugin signs students in only over HTTPS.
- `./run.sh test --until S42` runs the exam up to one stage.
- `./run.sh provision-seb` creates the connection to Moodle, the exam configuration and the exam template in SEB Server.
- `.env.example`, tests of the scripts, CI with the whole exam on real servers, test plan.

### Changed

- A run ends with an error when a stage was skipped, except S70.
- S41 checks that the student is signed in before it expects the quiz to stay closed.
- S43 checks site administrators only. The plugin signs teachers in like students.
- S53 looks for the quit link on the quiz page and compares it with the address at which SEB closes.
- PostgreSQL 17, which Moodle 5.3 needs.
- The version of SEB Server comes from `SEBSERVER_SETUP_REF`.

### Fixed

- The setup stopped on a fresh clone: `.env.example` was missing, scripts were not executable, the names of the services of SEB
  Server had changed, Apache could not read `config.php`, and the generators for the questions were missing.
- The setup stopped on Moodle 5.3, which no longer has the old function for tokens.
- The quiz had no maximum grade.
- Calls to SEB Server were refused without a content type, and some paths were wrong.
- Compressed SEB files could not be read.
- `./run.sh test -k S42` found no test.
- After `./run.sh down` and `./run.sh up` Moodle answered every request with "forbidden".
- Copies of files in the main folder that nothing used.
