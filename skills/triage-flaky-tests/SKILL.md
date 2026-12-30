---
name: triage-flaky-tests
description: Separate flaky tests from consistent failures and missing tests by comparing JUnit XML across repeated runs of one commit. Use for intermittent CI failures in XCTest, Swift Testing, Gradle, Espresso, Jest, pytest or any runner that exports JUnit.
---

Compare runs of the same commit, configuration and test selection. Different commits show regressions, not flakiness. Keep each run's report, exit status and log in its own folder. If only one run exists, rerun before labeling anything. Agree on the number of runs first and count infrastructure failures separately.

From this skill directory run `python3 scripts/compare.py run-1 run-2 run-3`. Each argument is one run, given as an XML file or a folder searched recursively. Retries inside a run count as extra outcomes. A run with a truncated XML file is left out and listed under `incomplete`, so its missing tests are not reported as absent. Read its log and count it as an infrastructure failure. Check that the runs under `compared` finished and share one commit, since a crashed run can also leave valid but partial files.

- `mixed` → passed and failed on the same code. This is the flaky set.
- `always-failed` → treat as a real failure until shown otherwise. Do not retry or quarantine it.
- `absent-in-some-runs` → often a crash, timeout or changed selection that hides behind a smaller total. Check the log where it disappeared.
- `skipped-in-some-runs` → find the runtime condition.

A test that passed every time is unproven. A test failing 5% of the time passes ten straight runs about 60% of the time. State the run count with each conclusion.

For each mixed test, compare messages and timing. Then change one variable. Run it alone, then after its usual predecessor, then in parallel and serial. Passing alone but failing in the suite suggests shared state. Failing only under load suggests a timing assumption. Failing near midnight or in one region suggests clock or locale. Several tests failing together suggests a shared fixture or service.

Prefer controlling the clock, waiting on a condition or isolating state. A longer sleep or automatic retry lowers the failure rate and keeps the defect. If quarantine is needed to unblock a team, propose an owner and an expiry date and keep the test running outside the gate.

Report run count, tests per status, leading cause with evidence, one next experiment and what remains unproven.
