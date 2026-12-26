# 01 · Quick start — from zero to your first report

> Audience: anyone. You do **not** need to be a developer or system administrator.
> Time: about 45 minutes the first time (most of it waiting for downloads). Later runs: 5–10 minutes.

![architecture](images/architecture.svg)

## What you need

| You need | Why | How to check |
|---|---|---|
| A computer with **8 GB RAM** (16 GB better) and **20 GB free disk** | Moodle + SEB Server + browsers run in containers | — |
| **Docker Desktop** (Windows/macOS) or Docker Engine (Linux) | Runs everything in a self-contained way | Open it; it must say "Running" |
| **Git** (or download the project as a ZIP) | To get the kit | `git --version` |
| Free ports 8000, 8443, 8080, 8090, 3000 and 3306 | Moodle uses the first two (changeable), the demo setup of SEB Server the others (fixed) | — |
| Internet during setup | Downloads Moodle, the plugin, SEB Server | — |
| Windows only: **WSL2** | Lets the same `run.sh` work on Windows | In PowerShell: `wsl --status` |

## Step 1 — Install Docker
1. Go to <https://www.docker.com/products/docker-desktop/> and install Docker Desktop.
2. Start it and wait until the whale icon says **Docker Desktop is running**.
3. Windows: Docker Desktop → Settings → *Resources → WSL integration* → switch on your distribution.

## Step 2 — Get the kit
```bash
git clone https://github.com/nexterday/moodle-sebserver-sebclient-automatedtests.git seb-e2e
cd seb-e2e
```
No git? Download the ZIP, unpack it, and open a terminal **inside** the folder (Windows: in the folder, type `wsl` in the address bar).

## Step 3 — First setup
```bash
./run.sh setup
```
(Windows PowerShell without WSL shell: `.\run.ps1 setup`.)

What happens, in order — you can follow the details in `./run.sh logs moodle`:

| # | What the script does | Typical time |
|---|---|---|
| 1 | Creates `.env` (ports, passwords) and `config/settings.yaml` (what to test) from the examples | seconds |
| 2 | Downloads the official SEB Server docker setup | 1 min |
| 3 | Builds and starts Moodle 5.x with an HTTPS address, installs the SEB Server plugin, creates the test course, quiz (5 pages), teacher and two students | 10–25 min |
| 4 | Starts SEB Server | 2–5 min |
| 5 | Creates the **Moodle link** (Assessment Tool), an exam configuration and the **exam template** in SEB Server | 1 min |

When finished it prints: **Done. Next: ./run.sh test**.

### If the link or the template is missing
Run `./run.sh provision-seb` once more. If that does not help, create them by hand:
1. Open <http://localhost:8080>, log in (`super-admin` / the password from `.env`, default `admin`).
2. *Assessment Tool Setup → Add*: name **Moodle E2E**, type **Moodle with SEB Server Plugin**, URL `http://host.docker.internal:8000`, user `sebserver_ws` and the password from `state/moodle-provision.json`. Activate it.
3. *Exam Template → Add*: name **E2E Template**; choose a configuration template, mark it as institutional default and allow its use in the learning system.
4. Run `./run.sh doctor` — it must report every prerequisite as present.

## Step 4 — Run the test
```bash
./run.sh test
```
Takes one to three minutes. Watch the dots; when done it prints the result and the report path.

## Step 5 — Open the report
Open `reports/latest.html` by double-clicking it (any browser). Green = good. Red = the report tells you what broke. How to read it: [07](07-reading-the-report.md).

## Daily use
| I want to… | Command |
|---|---|
| Run everything | `./run.sh test` |
| Run the exam only up to one stage | `./run.sh test --until S42` |
| Check the setup | `./run.sh doctor` |
| See running services | `./run.sh status` |
| Stop (keep data) | `./run.sh down` |
| Start again | `./run.sh up` |
| Wipe everything and start fresh | `./run.sh reset` then `./run.sh setup` |
| Try the kit without Moodle (fake stack) | `./run.sh selftest` |

## Testing your own servers instead of the built-in ones
Edit `config/settings.yaml` → `moodle.url`, `sebserver.url`, the admin accounts. Details: [03](03-configuration.md#point-it-at-existing-servers).

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
