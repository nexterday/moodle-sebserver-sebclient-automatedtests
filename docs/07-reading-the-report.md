# 07 · Reading the report

Open `reports/latest.html` (a single file — you can email it).

![passed](images/report-sample-passed.png)

| Area | Meaning |
|---|---|
| **Banner + ring** | Overall verdict: *All systems go* (green), *Something is broken* (red), *Incomplete*. The ring shows % of the stages that ran and passed |
| **"It broke at …" box** | The **first** failed stage, its system, and the plain-language hint. Start here |
| **4 system cards** | Moodle · SEB Server · Moodle ⇄ SEB Server (the link) · SEB client. Each: *Verified / Partly verified / Needs attention / Not verified*, and counts of passed / failed / skipped |
| **Journey strip** | All 21 stages in order, coloured |
| **Stage cards** | Click to expand: **Steps** (what was done), **Evidence** (facts: versions, keys, HTTP codes), **Error**, **Hint**, **Screenshots**, **Logs** (service log excerpts, browser console) |
| **Filters** | All / Failed / Passed / Skipped |
| **Trend chart** | Pass rate of previous runs (history is kept in `reports/history.json`) |
| **Environment** | Versions, URLs, time. Passwords/tokens are masked |

![failed](images/report-sample-failed.png)

## Colours
Green = passed · Red = failed · Grey = skipped (**a dependency failed**, or no real-client data) — grey is *not* a problem on its own.

## What "Not verified" means
No stage for that system passed *and* ran. For SEB client this is normal until the simulated stages run or real-client results exist.

## Sharing
Send `report.html` from `reports/<run-folder>/` (screenshots are embedded). Do **not** share it publicly if your logs contain real names.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
