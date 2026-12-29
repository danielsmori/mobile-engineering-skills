---
name: recover-test-report
description: Diagnose JUnit XML ingestion failures in Swift Testing or XCTest CI and recover a separate diagnostic copy when invalid control bytes interrupt parsing.
---

Preserve the original report, runner exit code and xcresult or raw test log. Distinguish runner failure, reporter failure and CI ingestion failure. Use trusted local UTF-8 reports with unnamespaced testsuite or testsuites roots.

From this skill directory run `python3 scripts/recover.py /absolute/report.xml`. It reports zero-based byte offsets of forbidden non-NUL ASCII controls and counts testcase elements and their direct failure, error and skipped children after in-memory replacement. Counts include repeated attempts. They may differ from suite totals.

When a diagnostic copy is useful, append `--copy /new/path/diagnostic.xml`. The helper replaces each offending byte with U+FFFD and checks XML parsing before writing exclusively. NULs, DTDs, unsupported encodings or remaining parse failures require investigation. For truncation check runner termination and artifact transfer. Avoid inventing closing tags or dropping failures.

Report offsets, observed case counts, comparison with runner evidence and any unresolved discrepancies. A parseable copy cannot establish a green build. Keep it separate from published CI results. Trace offending controls back to captured output or the reporter and propose a clean rerun with the smallest change.
