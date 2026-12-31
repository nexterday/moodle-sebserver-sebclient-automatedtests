# 06 · Real SEB clients (Windows & macOS)

<picture><source media="(prefers-color-scheme: dark)" srcset="images/table-scope-dark.svg"><img src="images/table-scope-light.svg" width="100%" alt="Two ways to test. The simulated SEB is run by the kit, in Docker, and shows that the three systems work together. The real SEB is run by a person on Windows or macOS and shows that the computer is locked as well."></picture>

**Layer A** (simulated SEB, automatic) proves that Moodle and SEB Server behave correctly towards something that *sends SEB's proof*. **Layer B** proves it with the *real application* — the only way to prove the lock-down, the real config file handling, the `sebs://` link and the real JavaScript API.

A real SEB takes over the whole computer, so a script cannot safely click inside it. Layer B is therefore **semi-automatic**: a person does the student part (3 minutes), the script verifies everything in Moodle and SEB Server and writes the result into the report (stage S70).

## Prepare the computer (once)
| | Windows 10/11 | macOS |
|---|---|---|
| Install SEB | <https://safeexambrowser.org/download_en.html> → *SEB for Windows* | same page → *SEB for macOS* (into /Applications) |
| Python 3 | <https://www.python.org/downloads/> (tick *Add to PATH*) | usually present; else python.org |
| Network | The computer must open Moodle at the same address as in `config/settings.yaml`. If Moodle runs on another machine, set `PUBLIC_HOST` in `.env` to that machine's name/IP **before** `./run.sh setup` (so everything agrees). | same |
| Certificate | The built-in Moodle uses a home-made certificate that SEB does not know. On the machine with the kit: `docker cp sebe2e-moodle-moodle-https-1:/data/caddy/pki/authorities/local/root.crt .` Import `root.crt` on the test computer as a trusted root certificate, and remove it after the test. | same (Keychain Access) |
| The kit | Copy the whole kit folder (with `state/moodle-provision.json`) to this computer | same |

## Run
**Windows** — in the kit folder: right-click `real-client\windows\run-real-client.ps1` → *Run with PowerShell*.
**macOS** — Terminal: `./real-client/macos/run-real-client.sh`.

The script then:
1. finds SEB and its version;
2. opens the quiz page in your normal browser;
3. prints the checklist: log in as the test student → open the quiz → **Launch SEB** → SEB must log you in by itself → answer every page → submit → quit SEB via the link;
4. watches Moodle until the attempt is *finished*;
5. asks SEB Server whether it lists a real client for this exam ("unknown" when it does not answer, which is no failure);
6. writes `state/real-client-results/<os>-<time>.json`.

Copy those JSON files into `state/real-client-results/` of the machine that runs `./run.sh test` (or run the tests there); the next report shows S70 with the OS and SEB version.

## Result file
```json
{"os": "Windows 11", "seb_version": "3.9.0", "ok": true, "summary": "...", "sebserver_connection": true}
```
`sebserver_connection` may be `true`, `false` or `"unknown"`.

## Limits (be aware)
* Not yet run on all versions (and OS) — expect small adjustments (SEB install paths, versions).
* Fully automatic real-SEB clicking (UI automation) is intentionally not included: it is fragile and SEB blocks many automation tricks by design.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
