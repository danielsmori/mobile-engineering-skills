---
name: review-request-sharing
description: Audit coalesced iOS GET requests for mixed account scopes and premature transport cancellation.
---

Map each flight to a unique underlying transport lifetime. A join attaches a caller and a leave detaches it. Use matching caller and scope on leave. For transport cancel or finish use a dash in both fields. A caller cancelling its own wait is a leave. Scope represents equivalent response access and content, including account, locale and relevant headers. Never use raw credentials.

Check the coalescing key against method, URL, query and response-varying inputs. Compare against a policy where the last subscriber releases the transport. A timeout or forced sign-out may legitimately cancel a live flight. Check that a late completion cannot evict a newer flight for the same key. Test two subscribers with independent cancellation using a fake transport.

## Replay evidence

From this Skill directory run `python3 scripts/analyze.py /absolute/path/trace.csv`. Use a local UTF-8 CSV in observed order with header `flight,caller,scope,event` and event values `join leave cancel finish` separated here by spaces. Use synthetic identifiers. Exclude tokens, payloads, receipts and personal data. If the trace is incomplete or concurrent ordering is uncertain, identify what instrumentation would resolve it. An empty JSON list only covers the recorded events.

Return each relevant line, observed sequence, likely code owner and one regression test. Separate observed behavior from proposed changes. If only source is available, trace the callbacks manually and label any simulated trace as hypothetical.
