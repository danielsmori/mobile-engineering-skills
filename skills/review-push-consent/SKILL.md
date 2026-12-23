---
name: review-push-consent
description: Review iOS APNs and messaging SDK registration order against an app-defined opt-in gate.
---

Identify the app’s actual policy and SDK configuration first. The replay assumes backend registration requires explicit opt-in. An APNs callback alone does not prove a backend registration. Map register to the gated operation, grant to confirmed permission under that policy and revoke to its withdrawal.

Use a unique session per consent scope and seed persisted state at launch if known. Unknown means no decision was observed. Check automatic SDK initialization, token refresh, account changes and stale asynchronous callbacks after revocation. Test both callback orders and ensure a late callback rechecks current consent. Avoid changing notification settings during review.

## Replay evidence

From this Skill directory run `python3 scripts/analyze.py /absolute/path/trace.csv`. Use a local UTF-8 CSV in observed order with header `session,event` and event values `grant revoke apns register` separated here by spaces. Use synthetic identifiers. Exclude tokens, payloads, receipts and personal data. If the trace is incomplete or concurrent ordering is uncertain, identify what instrumentation would resolve it. An empty JSON list only covers the recorded events.

Return each relevant line, observed sequence, likely code owner and one regression test. Separate observed behavior from proposed changes. If only source is available, trace the callbacks manually and label any simulated trace as hypothetical.
