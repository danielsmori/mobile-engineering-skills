---
name: audit-android-page-size
description: Find Android native libraries that fail 16 KB page size support in an APK, AAB or AAR. Use for Google Play 16 KB warnings, blocked updates, UnsatisfiedLinkError or crashes on 16 KB devices, including React Native, Flutter and Unity apps.
---

Use the release artifact that will be uploaded. Debug builds can package different libraries. Google Play applies the requirement to apps targeting Android 15 or higher on 64-bit devices. Check the current date and wording at https://developer.android.com/guide/practices/page-sizes before stating a deadline.

From this skill directory run `python3 scripts/check.py /absolute/path/app-release.aab`. APK, AAR, a single .so and a folder of .so files also work. Only arm64-v8a and x86_64 libraries are judged. Each finding needs a different fix.

- `load-alignment` → a LOAD segment is aligned below 16 KB. The library must be rebuilt or upgraded. Repackaging cannot fix it.
- `relro-end` → writable data follows GNU_RELRO on the same 16 KB page and becomes read-only at load. LOAD alignment looks correct, so checks that only read alignment miss it. Relink with a current NDK.
- `zip-offset` → the library is fine but an uncompressed APK entry starts off a 16 KB boundary. Upgrade to AGP 8.5.1 or higher, or rerun zipalign with `-P 16` before signing.

Trace each library to its owner before changing anything. Search the resolved dependency graph and the AAR contents for the filename. Prefer the smallest dependency upgrade that ships a compliant build and check its release notes. For libraries built in the project, NDK r28 or higher aligns to 16 KB by default. On r27, enable flexible page sizes. If a vendor has no compliant release, say so and list the options with their cost.

An empty list covers packaging only. Search project C and C++ for hardcoded 4096, PAGE_SIZE and mmap offsets. Then run the main native flows on a 16 KB emulator and confirm `adb shell getconf PAGE_SIZE` prints 16384. Backcompat mode can hide a failure, so check whether the system warned about it.

Report each library, ABI, issue, owning dependency and version, proposed change and what remains untested on a 16 KB device.
