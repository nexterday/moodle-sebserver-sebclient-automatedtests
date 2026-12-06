# 09 · Glossary

| Term | Plain meaning |
|---|---|
| **Moodle** | The e-learning website with courses and quizzes |
| **Quiz / attempt** | The exam; one try of it by a student |
| **SEB (Safe Exam Browser)** | A locked browser: no other apps/websites while the exam runs |
| **SEB Server** | Management server for SEB: prepares exams, monitors students |
| **Plugin `quizaccess_sebserver`** | Moodle add-on that adds the "SEB Server" section to quiz settings |
| **Assessment Tool (LMS Setup)** | The saved link inside SEB Server to your Moodle |
| **Exam template** | Preset of SEB settings a teacher picks |
| **Config Key** | Fingerprint (SHA-256) of the SEB settings; Moodle compares it |
| **Browser Exam Key** | Fingerprint of the SEB application itself |
| **JavaScript API** | How SEB hands its keys to the web page (standard way) |
| **Request headers** | Same keys sent with every request (fallback) |
| **.seb file / `sebs://` link** | Launch file / link that starts SEB with the right settings |
| **Web service / token** | Moodle's API and the password SEB Server uses for it |
| **REST API** | Programs talking to each other over web addresses |
| **Docker / container** | Self-contained mini-computer running one program |
| **Docker Compose** | Starts several containers together |
| **Playwright** | Tool that controls a browser like a person |
| **pytest** | The test runner |
| **Stage (S00…S70)** | One numbered check in the journey |
| **Selftest** | Test of the kit against a fake stack |
| **Simulated vs real SEB** | Layer A vs layer B ([06](06-real-seb-clients.md)) |
| **Headless** | Browser without a visible window |

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
