---
name: audit-privacy-manifest
description: Find required reason APIs in a built iOS app, extension or framework that its PrivacyInfo.xcprivacy does not declare. Use for ITMS-91053 missing API declaration emails, App Store Connect privacy manifest rejections or checking third-party SDKs before upload.
---

Inspect the built .app from the archive, normally under Products/Applications in the .xcarchive. Source searches miss precompiled SDKs. If there is a rejection email, keep its exact category and file path.

From this skill directory run `python3 scripts/check.py /absolute/path/App.app`. Each app, extension and framework is judged against its own manifest, because one bundle cannot declare for another.

- `undeclared` → the binary contains a listed symbol and its bundle declares no valid reason for that category.
- `only-in-resource-bundle` → a statically linked package ships its manifest in a nested .bundle. Developers report mixed results with this layout. Compare with the email before duplicating the entry in the app manifest.
- `reason-not-listed`, `no-reason` and `unknown-category` → the manifest entry itself is wrong. A code from another category is a common paste error. Apple updates the list, so check https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api before calling a new code invalid.

A symbol match is evidence of a reference. It does not show that the code runs. Selector names such as systemUptime can also belong to unrelated classes. Swift runtime libraries are skipped. An empty list does not cover APIs reached dynamically or the rest of App Review.

Find who introduced each symbol. For app code, search the source and read how the value is used. For a static SDK, check the link map or remove the package in a scratch copy. Update the SDK when a newer version ships a manifest.

Never pick a reason code because it silences the email. Quote the actual use, match it to Apple's wording and show the candidate reason for the owner to confirm. If no listed reason fits, propose removing the call. The declaration is a statement to Apple about behavior.

Report bundle, category, symbols, owner, observed use, proposed reason and anything unconfirmed. After a change, rebuild and rerun on the new archive.
