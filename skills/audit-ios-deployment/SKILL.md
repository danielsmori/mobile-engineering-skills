---
name: audit-ios-deployment
description: Investigate minimum iOS version mismatches between a built iPhone app and embedded frameworks or extensions using Info.plist evidence.
---

Use the same device archive and configuration for all inputs. Identify the host app and embedded bundles under Frameworks and PlugIns. Exclude watchOS, simulator and unrelated platform products. Use built Info.plist files because source plists may contain unresolved variables.

From this skill directory run `python3 scripts/check.py /path/App.app/Info.plist /path/Kit.framework/Info.plist` with additional embedded plist paths as needed. XML and binary plists work. Missing platform metadata assumes iOS, so confirm origin. A missing or nonnumeric embedded minimum is unknown. Triplets compare numerically with trailing zeroes.

Trace each higher minimum to the owning target, package or prebuilt SDK. Compare effective IPHONEOS_DEPLOYMENT_TARGET for the matching configuration. Check the binary's deployment metadata and how it is linked before claiming a launch failure. An extension can legitimately target a narrower OS range. A lower framework minimum alone needs no change.

Report host version, each bundle path, observed minimum, uncertainty and a targeted verification on the oldest supported OS. Prefer testing a compatible dependency version before proposing a product-wide minimum increase. Never patch a signed archive to change its declared support.
