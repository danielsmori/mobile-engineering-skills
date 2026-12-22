# Mobile Engineering Skills

Three Skills for Codex and Claude Code help iOS engineers reproduce failures before changing code. Each comes with a small local tool, a working example and a test that checks the result.

**[Try a demo](#try-a-demo) · [Install](#install) · [Run the tests](#run-the-tests) · [Contribute](#contribute)**

| When you see… | Use | What you get |
|---|---|---|
| A snapshot fails on CI even though the screens look alike | [triage-snapshot](skills/triage-snapshot/SKILL.md) | Image dimensions, color profile evidence and a controlled rerun plan |
| An actor isolation error inside a generated file | [migrate-generated-swift](skills/migrate-generated-swift/SKILL.md) | A compiler comparison and a fix at the source of generation |
| A PATCH request succeeds but the old value remains | [review-api-optionality](skills/review-api-optionality/SKILL.md) | A three-case JSON comparison showing where intent disappears |

## Try a demo

Run these examples from the repository root on macOS with Xcode Command Line Tools and Swift 6. The demos work without an agent, simulator, account or network connection. Each block uses a fresh temporary directory.

### 1. Why did the nickname survive?

Suppose the server keeps omitted fields and clears fields sent as null. Compare a [synthesized Codable model](examples/wire/Model.swift) with a [presence-aware model](examples/wire/Explicit.swift).

```sh
work=$(mktemp -d)
for model in Model Explicit; do
  swiftc skills/review-api-optionality/scripts/Probe.swift "examples/wire/$model.swift" -o "$work/probe"
  "$work/probe" nickname '"Ada"'
done
```

| Incoming JSON | Synthesized output | Presence-aware output |
|---|---|---|
| `{}` | `{}` | `{}` |
| `{"nickname":null}` | **`{}`** | `{"nickname":null}` |
| `{"nickname":"Ada"}` | `{"nickname":"Ada"}` | `{"nickname":"Ada"}` |

Both models accept all three inputs. Only the second preserves the clear operation. Check the endpoint contract before adding that complexity to an app.

> Use $review-api-optionality on examples/wire/Model.swift. Missing means keep and null means clear. Show which round trip loses an update.

### 2. Is it the color profile?

```sh
root=$PWD
work=$(mktemp -d)
(cd "$work" && swift "$root/examples/snapshot/make.swift")
for candidate in wide edit large; do
  swift skills/triage-snapshot/scripts/inspect.swift "$work/base.png" "$work/$candidate.png"
done
```

The [fixture generator](examples/snapshot/make.swift) draws a 64 × 32 rectangle. The first comparison changes the profile, the second clears one pixel and the third doubles the width. **The one-pixel change is invisible to metadata inspection.** The tool never writes to either image.

> Use $triage-snapshot to compare base.png and edit.png in the fixture directory. Explain what matching metadata rules out and what still needs a pixel comparison.

### 3. Where should the actor annotation go?

```sh
bash skills/migrate-generated-swift/scripts/check.sh examples/generated/Before.swift
```

The first command intentionally returns a failure. The [factory](examples/generated/Before.swift) calls a main-actor initializer from a synchronous nonisolated method. Now try the [corrected factory](examples/generated/After.swift).

```sh
bash skills/migrate-generated-swift/scripts/check.sh examples/generated/After.swift
```

Both language modes should pass. This compares modes in the same installed compiler. A real project still needs its iOS target and callers checked.

> Use $migrate-generated-swift to compare the two factories in examples/generated. Assume a template owns the factory. Explain the caller impact and how to verify regeneration.

## Install

From the repository root, choose your client. The installer copies each Skill into your personal discovery directory and skips existing entries, including symlinks.

| Client | Install | Location | Invoke |
|---|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `bash install.sh codex` | `~/.agents/skills/` | `$triage-snapshot` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `bash install.sh claude` | `~/.claude/skills/` | `/triage-snapshot` |

For both clients, run `bash install.sh both`. Start a fresh session. The example prompts above use Codex syntax. In Claude Code, start with the slash command and follow it with your request.

```text
/review-api-optionality Check examples/wire/Model.swift. Missing means keep and null means clear. Which update is lost?
```

For project-only use, copy the desired Skill folders into `.agents/skills/` or `.claude/skills/` at your project root. Keep each folder intact. Both clients use the same SKILL.md and helpers. The agents/openai.yaml file supplies optional Codex UI metadata. Demo fixtures stay in this checkout.

## Run the tests

```sh
python3 -m unittest discover -s tests -v
```

The [suite](tests/test_examples.py) uses Python's standard library and runs the actual Swift tools in temporary directories. It checks profile differences, a hidden pixel edit, resizing, missing files, isolation diagnostics, null handling and invalid input types. CI runs the same suite on macOS. These tests exercise the helpers. Use the example prompts to evaluate agent judgment separately.

## Contribute

Start with a small, synthetic failure that others can reproduce. Include a counterexample where the obvious fix would be wrong. For a new Skill, add a self-contained folder under skills, a runnable fixture under examples and an assertion under tests. Keep customer screenshots, credentials and proprietary build logs out of fixtures.

The first three investigations were inspired by public reports in [Swift Snapshot Testing](https://github.com/pointfreeco/swift-snapshot-testing/issues/1083), [SwiftGen](https://github.com/SwiftGen/SwiftGen/issues/1110) and [Swift OpenAPI Generator](https://github.com/apple/swift-openapi-generator/issues/906). The examples isolate related Swift behaviors and make no claim about the current status of those projects.

[MIT license](LICENSE)
