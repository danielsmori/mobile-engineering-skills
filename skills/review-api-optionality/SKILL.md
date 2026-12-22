---
name: review-api-optionality
description: Audit Swift Codable and generated API clients for missing keys, explicit null and concrete values in JSON requests or responses, especially PATCH.
---

Identify the endpoint, direction, schema version, required list and null allowance. Resolve references and unions. Required controls key presence. Nullable controls allowed values. Confirm server update semantics separately from schema validity.

Trace the actual wire key through CodingKeys, custom coding methods and any transport encoder. For a one-field Codable reduction named Model, compile from this skill directory on a trusted local fixture.

```sh
work=$(mktemp -d)
swiftc scripts/Probe.swift /absolute/path/Model.swift -o "$work/probe"
"$work/probe" nickname '"Ada"'
```

The probe prints decoded then re-encoded JSON for absent, null and value using Foundation defaults. Use synthetic values. A decode failure can come from another required field. Supply valid siblings in a temporary copy if needed. For outbound-only models exercise the real request builder with all three intended operations. A reduced round trip alone cannot prove production behavior.

Return a table of input, expected semantics, observed bytes or error and verdict. If omission preserves and null clears, collapsing them loses intent. Consider a presence flag plus contains and explicit encoding, or a three-state field with keyed container logic. If the contract treats both identically, explain why no change is needed. Add or propose a regression assertion at the actual transport boundary.
