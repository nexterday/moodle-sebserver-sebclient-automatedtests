# 04 · Customising — common changes, step by step

After any change run `./run.sh test` again. Nothing needs rebuilding unless noted.

## A. More (or different) quiz pages and question types
1. Open `config/settings.yaml` → `course.pages`.
2. Each line is one page; list the question types on it: `[truefalse]`, `[multichoice, shortanswer]` … Allowed: truefalse, multichoice, shortanswer, numerical, essay.
3. The quiz is created at the **first setup**. To apply: `./run.sh reset` + `./run.sh setup` (or edit the quiz in Moodle by hand and keep the numbers equal).

## B. Different names / users
`users.*`, `course.*` in settings.yaml. Passwords must satisfy Moodle's password policy (upper, lower, digit, symbol).

## C. Another Moodle version
`.env` → `MOODLE_BRANCH=MOODLE_500_STABLE` → `./run.sh reset` → `./run.sh setup`.

## D. Another SEB Server version
`.env` → `SEBSERVER_SETUP_REF` = a tag of [seb-server-setup](https://github.com/SafeExamBrowser/seb-server-setup/tags) → `./run.sh reset` → delete `docker/sebserver/upstream` → `./run.sh setup`. The kit was written against SEB Server 2.2; for 3.0 expect to adjust `sebserver.api_paths`.

## E. Slower computer
Raise `timeouts.*`. Watch the browser: `browser.headless: false`, `slow_mo_ms: 300` (run the test on your own machine with Python, see [05](05-adding-tests.md#running-without-docker)).

## F. A button is not found (page text changed)
Edit `config/selectors.yaml`. Alternatives are separated by commas. How to find a selector: open the page in Chrome → right-click the button → *Inspect* → right-click the highlighted line → *Copy → Copy selector*. Example:
```yaml
moodle:
  launch_seb_button: "a:has-text('Start Safe Exam Browser'), a[href^='sebs://']"
```

## G. Better failure explanations
Add to `config/hints.yaml` (new entries at the top): `match` (a word or pattern appearing in the error), `title` and `body` (the plain explanation). Rebuild an old report: `./run.sh report`.

## H. Different report look/title
`title` in settings; template `sebe2e/templates/report.html.j2` (HTML + Jinja2).

## I. Nightly run
Linux/macOS: `crontab -e` → `0 2 * * * cd /path/seb-e2e && ./run.sh test`. Windows: Task Scheduler running `wsl -e bash -lc "cd /path/seb-e2e && ./run.sh test"`. History appears as the trend chart in the report.

---
*© 2026 [nexterday](https://github.com/nexterday) · MIT License*
