# Security

Please report faults privately with "Report a vulnerability" in the tab "Security" of the repository. This is a spare-time
project; I answer as soon as I can.

- The built-in servers are for tests only. Their passwords are public in `.env.example`, and Moodle is set up to call
  addresses in the local network. Do not make them reachable from the internet.
- `state/` holds the web service token of the test Moodle. The report hides passwords and tokens, the log files in
  `reports/service-logs` may hold more. Read them before you pass them on.
- When S41 or S43 fails on a server of your own, the lock of the quiz or the sign-in of administrators is broken. Tell the
  authors of the plugin or of SEB Server first and give them time before you write about it.
