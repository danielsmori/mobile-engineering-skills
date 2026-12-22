---
name: triage-snapshot
description: Diagnose failing iOS or SwiftUI image snapshot tests when rendering, color profiles, simulator settings or layout may explain a visual diff.
---

Preserve the original baseline, failure image and test configuration. Identify which image is expected. If only a diff overlay is available, request the pair before attributing the failure to color.

Run `swift scripts/inspect.swift expected.png actual.png` from this skill directory with absolute image paths on macOS. The ordered JSON array reports pixel dimensions and ImageIO profile names. Missing profile metadata stays unknown. This helper does no pixel comparison.

- Different dimensions → compare point bounds and display scale independently, then window attachment, safe area, content size category and locale. Avoid resizing away a layout regression.
- Same dimensions with different profiles → compare copies converted through color management to one space. Assigning a new tag changes interpretation. Check for remaining localized changes before attributing the failure to profiles.
- Matching metadata → inspect actual changed pixels. For shifting text, compare fonts and OS builds. For intermittent failures, repeat the same test with fixed data, animations and time. Check whether the renderer uses drawHierarchy or layer rendering.

Report the observations, leading explanation, strongest competing explanation and one rerun changing a single variable. Keep baseline acceptance and tolerance changes separate from diagnosis. State which checks were actually run.
