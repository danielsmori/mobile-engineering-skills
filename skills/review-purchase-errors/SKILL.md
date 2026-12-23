---
name: review-purchase-errors
description: Trace duplicate iOS StoreKit purchase or restore alerts and cancellation handling.
---

Use one attempt per purchase or restore including retries. Start each sequence at its terminal result. Record one alert per actual presentation, with owner naming the presenter. Distinguish cancellation from declined payment, deferred approval and a successful restore with no entitlement. Keep pending transactions outside this terminal-only model.

Compare SDK presentation defaults with app callbacks and SwiftUI alert bindings. Check whether a cancellation alert is intentional. A failure without an alert may have inline feedback. Verify before recommending a single presentation owner. Replay with fake results and assert presentation counts without initiating a transaction.

## Replay evidence

From this Skill directory run `python3 scripts/analyze.py /absolute/path/trace.csv`. Use a local UTF-8 CSV in observed order with header `attempt,event,owner` and event values `failure cancel success alert` separated here by spaces. Use synthetic identifiers. Exclude tokens, payloads, receipts and personal data. If the trace is incomplete or concurrent ordering is uncertain, identify what instrumentation would resolve it. An empty JSON list only covers the recorded events.

Return each relevant line, observed sequence, likely code owner and one regression test. Separate observed behavior from proposed changes. If only source is available, trace the callbacks manually and label any simulated trace as hypothetical.
