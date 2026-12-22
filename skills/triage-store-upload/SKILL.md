---
name: triage-store-upload
description: Reconcile missing, processing or failed App Store screenshot uploads by locale and display from an expected inventory and an exported status snapshot.
---

Match app version, platform, localization and capture time before comparing. Prepare two local UTF-8 CSV files with exact headers in this order.

- Expected uses `locale,display,filename`.
- Observed uses `locale,display,filename,state`. Normalize documented terminal success to complete, pending to processing and terminal failure to failed. Keep ambiguous states unchanged. These are local conventions. Preserve identifiers and case across both files.

From this skill directory run `python3 scripts/compare.py expected.csv observed.csv` with absolute input paths. Resolve duplicate keys using asset IDs and timestamps first. Identical filenames across different locales are valid. If filenames changed during upload, reconcile IDs before drawing conclusions.

Report counts by status and list unresolved keys with the next check. Missing can mean an incomplete export. Processing in one snapshot cannot establish a stall. Compare a later export for progress. For failed assets inspect validation messages before suggesting a targeted retry. Confirm unexpected rows with the owner. A matching name cannot prove content or order.

Stay offline for inventory comparisons. Do not retry, delete or replace assets as part of diagnosis.
