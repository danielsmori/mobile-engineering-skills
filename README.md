# Mobile Engineering Skills

Nine Skills for Codex and Claude Code help iOS engineers reproduce failures before changing code. Each comes with a small local tool, a working example and a test that checks the result.

**[Try a demo](#try-a-demo) · [Install](#install) · [Run the tests](#run-the-tests) · [Contribute](#contribute)**

Four more cover Android, release checks and any project that exports JUnit. See [Android, links and flaky tests](#android-links-and-flaky-tests).

| When you see… | Use | What you get |
|---|---|---|
| A snapshot fails on CI even though the screens look alike | [triage-snapshot](skills/triage-snapshot/SKILL.md) | Image dimensions, color profile evidence and a controlled rerun plan |
| An actor isolation error inside a generated file | [migrate-generated-swift](skills/migrate-generated-swift/SKILL.md) | A compiler comparison and a fix at the source of generation |
| A PATCH request succeeds but the old value remains | [review-api-optionality](skills/review-api-optionality/SKILL.md) | A three-case JSON comparison showing where intent disappears |
| A dependency may have raised the minimum iOS version | [audit-ios-deployment](skills/audit-ios-deployment/SKILL.md) | A numeric comparison of built app and embedded bundle minimums |
| App Store screenshot delivery appears stuck | [triage-store-upload](skills/triage-store-upload/SKILL.md) | A list of missing, pending and unexpected assets by locale and display |
| CI rejects a Swift test report | [recover-test-report](skills/recover-test-report/SKILL.md) | Invalid byte offsets, case counts and an optional diagnostic XML copy |
| Registration occurs before push opt-in | [review-push-consent](skills/review-push-consent/SKILL.md) | Registration events with unknown or revoked consent |
| Checkout shows two errors | [review-purchase-errors](skills/review-purchase-errors/SKILL.md) | A timeline of competing presenters by purchase attempt |
| Cancelling one caller breaks another | [review-request-sharing](skills/review-request-sharing/SKILL.md) | Shared flights with mixed scopes or active callers at cancellation |

## Try a demo

Run these examples from the repository root on macOS with Xcode Command Line Tools and Swift 6. The demos work without an agent, simulator, account or network connection. Demos 4–9 use only Python 3.9+ and its standard library.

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

### 4. Will every embedded bundle support the oldest iPhone OS we ship?

```sh
python3 skills/audit-ios-deployment/scripts/check.py examples/deployment/App.plist examples/deployment/Payments.plist examples/deployment/Support.plist
```

The synthetic Payments bundle declares 16.10, which is higher than the host’s 16.2. Support declares 16.2.0, which compares equal. A higher value warrants a linkage and device check before changing the app minimum.

### 5. Which screenshot needs attention?

```sh
python3 skills/triage-store-upload/scripts/compare.py examples/upload/expected.csv examples/upload/observed.csv
```

The [inventory](examples/upload/expected.csv) reuses one filename across three slots. The [export](examples/upload/observed.csv) shows the English phone image complete and the French phone image processing. The French tablet row is absent. Confirm export coverage before retrying. These CSVs use a local format and require no App Store credentials.

### 6. Did fixing the XML make the tests pass?

```sh
work=$(mktemp -d)
python3 examples/report/make.py > "$work/broken.xml"
python3 skills/recover-test-report/scripts/recover.py "$work/broken.xml" --copy "$work/diagnostic.xml"
python3 skills/recover-test-report/scripts/recover.py "$work/diagnostic.xml"
```

An escape byte from terminal formatting breaks XML parsing. The second inspection shows no invalid controls. Both inspections count two cases and **one failure**. Keep the runner exit status and original artifact.

### 7. Does receiving an APNs token trigger registration too early?

```sh
python3 skills/review-push-consent/scripts/analyze.py examples/traces/push.csv
```

In the [push trace](examples/traces/push.csv), the cold session registers twice. Line 3 lacks a recorded decision. Line 8 follows an explicit revocation. Only the latter establishes that the recorded decision was negative. The warm session has its own consent state.

### 8. Which layer presented the second alert?

```sh
python3 skills/review-purchase-errors/scripts/analyze.py examples/traces/purchases.csv
```

The [purchase trace](examples/traces/purchases.csv) shows the SDK and app presenting the same failure. A cancelled attempt also displays an alert. Check the final attempt for inline feedback before adding another presenter.

### 9. Can a caller cancel work that someone else still needs?

```sh
python3 skills/review-request-sharing/scripts/analyze.py examples/traces/requests.csv
```

The [request trace](examples/traces/requests.csv) mixes two account scopes on one transport. Cancelling it after caller A leaves interrupts caller B. The second transport cancels after everyone leaves and produces no findings.

These three examples use ordered, synthetic CSV events. Each linked Skill explains the event vocabulary. Map your own callbacks to these columns locally using opaque identifiers. Leave credentials, device tokens and receipts out of traces.

## Install

From the repository root, choose your client. The installer copies each Skill into your personal discovery directory and skips existing entries, including symlinks.

| Client | Install | Location | Invoke |
|---|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `bash install.sh codex` | `~/.agents/skills/` | `$triage-snapshot` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `bash install.sh claude` | `~/.claude/skills/` | `/triage-snapshot` |

In Claude Code you can install every Skill as one plugin instead. Use either the plugin or the installer, so each Skill appears once.

```text
/plugin install mobile-engineering-skills --marketplace danielsmori/mobile-engineering-skills
```

Plugin Skills carry the plugin name, as in `/mobile-engineering-skills:triage-snapshot`.

Already installed an earlier batch? Pull the latest checkout and rerun the installer to add the new folders. For both clients, run `bash install.sh both`. Start a fresh session. The example prompts above use Codex syntax. In Claude Code, start with the slash command and follow it with your request.

```text
/review-api-optionality Check examples/wire/Model.swift. Missing means keep and null means clear. Which update is lost?
```

Try these requests from the checkout. In Codex prefix the name with `$`. In Claude Code use `/`.

| Skill | Request |
|---|---|
| `audit-ios-deployment` | Compare App.plist against the other files in examples/deployment. What should I verify on device? |
| `triage-store-upload` | Compare both CSVs in examples/upload. Which slot is absent and which needs another observation? |
| `recover-test-report` | Generate the broken report using examples/report/make.py in a temporary directory and recover a copy. Did the cart test pass? |
| `review-push-consent` | Replay examples/traces/push.csv. Which registration needs more evidence? |
| `review-purchase-errors` | Find duplicate presenters in examples/traces/purchases.csv and propose a test. |
| `review-request-sharing` | Which cancellation in examples/traces/requests.csv affects a live subscriber? |

For project-only use, copy the desired Skill folders into `.agents/skills/` or `.claude/skills/` at your project root. Keep each folder intact. Both clients use the same SKILL.md and helpers. The agents/openai.yaml file supplies optional Codex UI metadata. Demo fixtures stay in this checkout.

## Android, links and flaky tests

These four need only Python 3.9+ and run on macOS or Linux.

| When you see… | Use | What you get |
|---|---|---|
| Google Play warns about 16 KB page sizes | [audit-android-page-size](skills/audit-android-page-size/SKILL.md) | Each failing 64-bit library and whether to rebuild, relink or repackage |
| ITMS-91053 missing API declaration | [audit-privacy-manifest](skills/audit-privacy-manifest/SKILL.md) | Undeclared required reason APIs by app, extension and framework |
| A link opens the browser instead of the app | [debug-app-links](skills/debug-app-links/SKILL.md) | The rule or identity that blocks it on iOS or Android |
| CI fails, then passes on rerun | [triage-flaky-tests](skills/triage-flaky-tests/SKILL.md) | Flaky, consistently failing and missing tests across runs |

### Which library blocks the Play update?

```sh
work=$(mktemp -d)
python3 examples/android/make.py "$work/demo.apk"
python3 skills/audit-android-page-size/scripts/check.py "$work/demo.apk"
```

Three libraries fail for three reasons. `libold.so` needs a rebuild and `libshifted.so` only needs repackaging. `libsneaky.so` **has correct 16 KB segment alignment and still fails**, because writable data shares a page with its read-only relocations. Google Play [requires 16 KB support](https://developer.android.com/guide/practices/page-sizes) for apps targeting Android 15 or higher and says updates without it cannot be released from February 1, 2027.

### Which SDK is missing its privacy declaration?

```sh
work=$(mktemp -d)
python3 examples/privacy/make.py "$work"
python3 skills/audit-privacy-manifest/scripts/check.py "$work/Shop.app"
```

The app declares boot time with a reason code that belongs to user defaults. The Analytics framework reads disk space without any manifest. The widget is correct and does not appear. The tool reports evidence. It never chooses a reason for you.

### Why does the order page open Safari?

```sh
python3 skills/debug-app-links/scripts/check.py apple examples/links/apple-app-site-association \
  --app-id ABCDE12345.com.example.shop --domain applinks:www.example.com \
  --url https://www.example.com/help/orders/42
```

The file has a rule for `/help/orders/*`. An earlier exclusion for `/help/*` matches first, so iOS keeps the link in the browser.

### Is it flaky or broken?

```sh
python3 skills/triage-flaky-tests/scripts/compare.py examples/flaky/run-1.xml examples/flaky/run-2.xml examples/flaky/run-3.xml
```

One test is flaky and one always fails. A third **disappears from the last run without failing**, which a pass or fail total would hide.

## What runs on your machine

The helpers are short Python, Swift and shell scripts that read the files you pass and print a report. They make no network requests and need no credentials. `recover-test-report` writes a new diagnostic copy when you ask for one. Probes compile your fixture in a temporary folder and run it, so use trusted source. There are no hooks, background processes or telemetry.

Some Skills suggest commands for your agent to run, such as fetching the association file from your own domain or its copy on Apple's CDN in `debug-app-links`. Your agent's permission settings apply to those.

## Run the tests

```sh
python3 -m unittest discover -s tests -v
```

The [suite](tests/test_examples.py) uses Python's standard library and runs the actual Swift tools in temporary directories. It checks profile differences, a hidden pixel edit, resizing, missing files, isolation diagnostics, null handling invalid input types, deployment versions, upload duplicates, XML recovery and installation for both clients. CI runs Swift examples on macOS and portable tests on Linux. The trace tests execute the helpers from both clients’ installation folders. These tests exercise the helpers. Use the example prompts to evaluate agent judgment separately.

## Contribute

Start with a small, synthetic failure that others can reproduce. Include a counterexample where the obvious fix would be wrong. For a new Skill, add a self-contained folder under skills, a runnable fixture under examples and an assertion under tests. Keep customer screenshots, credentials and proprietary build logs out of fixtures.

The first three investigations were inspired by public reports in [Swift Snapshot Testing](https://github.com/pointfreeco/swift-snapshot-testing/issues/1083), [SwiftGen](https://github.com/SwiftGen/SwiftGen/issues/1110) and [Swift OpenAPI Generator](https://github.com/apple/swift-openapi-generator/issues/906). The examples isolate related Swift behaviors and make no claim about the current status of those projects.

[MIT license](LICENSE)
