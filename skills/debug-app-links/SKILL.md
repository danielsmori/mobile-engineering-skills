---
name: debug-app-links
description: Diagnose iOS universal links or Android App Links that open the browser instead of the app by checking association files, entitlements, signing identity and URL rules. Use for apple-app-site-association, assetlinks.json or deep link verification failures.
---

Get one failing URL, the platform and OS version, how the link was tapped and which build is installed. Links from TestFlight, Play and a local build can carry different signing identities. Typing a URL in Safari, or following a link within the same domain, stays in the browser by design.

Save what the server returns with `curl -sS -D headers.txt -o association https://HOST/.well-known/apple-app-site-association` or the assetlinks.json path. Leave redirects off. Require status 200, valid HTTPS and no redirect. Android also requires content type application/json. Read identities from the signed build, not the project. Use `codesign -d --entitlements - App.app` on iOS and `apksigner verify --print-certs` on an APK installed from the store.

From this skill directory run the matching check offline.

```sh
python3 scripts/check.py apple /path/association --app-id PREFIX.bundle.id --domain applinks:www.example.com --url https://www.example.com/item/7
python3 scripts/check.py android /path/assetlinks.json --package com.example.app --sha256 AA:BB:...
```

Repeat `--domain` for every entitlement. Read `opens_app` first. It is true only when an entitlement covers the host and the first matching rule allows the URL. `route` describes that rule alone, so it can say `allowed` for a host the app does not claim. Order matters. An early exclusion beats a later match. `opens_app` is null and `route` is `undetermined` when the deciding rule uses `$(lang)`, `$(region)`, an undefined variable, decoded matching or repeated query items. Confirm those with `swcutil verify` on a Mac.

A clean file with a failing link points to delivery. On iOS compare the origin with `https://app-site-association.cdn-apple.com/a/v1/HOST`, since devices read Apple's cached copy. A firewall or bot filter can block that fetch. On Android run `adb shell pm get-app-links PACKAGE` and read the state per host. With Play App Signing, use the app signing certificate from Play Console. The upload key differs. This helper does not read Android intent filters, so check host, path and autoVerify in the merged manifest.

Report the failing layer, the evidence, the smallest change and how to retest. Changing a server file or signing setup needs the owner's approval. Allow for cache delay before judging a fix.
