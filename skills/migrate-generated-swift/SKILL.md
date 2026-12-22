---
name: migrate-generated-swift
description: Trace Swift concurrency diagnostics in generated iOS code to the generator, template or build configuration and verify a durable migration.
---

Locate the generated header, generation command, pinned version and owning template. Record the diagnostic with its call site and isolated declaration. Check target language mode, strict concurrency, default isolation and SDK before attributing the failure to Swift 6.

Reduce the generated accessor and its dependency to standalone Swift. On macOS run `bash scripts/check.sh /absolute/path/Fixture.swift` from this skill directory. It type-checks both language modes with the installed compiler and returns nonzero if either fails. It uses the host SDK. For UIKit imports or target-specific flags, use the project's existing iOS build instead. A missing module leaves the isolation question open.

For a synchronous UI factory calling a main-actor initializer, test the narrowest main-actor annotation at the factory boundary. Check callers including nonisolated protocol requirements. A background caller may need an asynchronous hop. Avoid broad unchecked conformances or suppressing diagnostics.

Prefer a verified generator upgrade or an owned template change. With edit authorization, regenerate in a clean temporary output, review unrelated churn, then type-check callers and regenerate twice to check stability. Otherwise supply the candidate diff and exact verification plan.

Report the owning input, before/after outcomes by mode, caller impact and any app build still unverified. An error in both modes is evidence against a Swift-6-only regression.
