"""Reconcile normalized screenshot inventory and exported upload states."""
import argparse
import csv
import json


def read(path, extra):
    fields = ["locale", "display", "filename"] + extra
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != fields:
            raise ValueError(f"{path} requires {fields}")
        result = {}
        for row in rows:
            if None in row or any(not (value or "").strip() for value in row.values()):
                raise ValueError(f"Invalid row at {path}:{rows.line_num}")
            key = tuple(row[field].strip() for field in fields[:3])
            if key in result:
                raise ValueError(f"Duplicate slot at {path}:{rows.line_num}")
            result[key] = row.get("state", "").strip().lower()
        return result


parser = argparse.ArgumentParser()
parser.add_argument("expected")
parser.add_argument("observed")
args = parser.parse_args()
try:
    expected = read(args.expected, [])
    observed = read(args.observed, ["state"])
    if not expected:
        parser.error("Expected inventory is empty")
    results = []
    for key in sorted(expected.keys() | observed.keys()):
        state = observed.get(key)
        if key not in expected:
            status = "unexpected"
        elif state is None:
            status = "missing"
        elif state in ("complete", "processing", "failed"):
            status = state
        else:
            status = "unknown"
        results.append(dict(zip(["locale", "display", "filename"], key),
                            state=state, status=status))
    print(json.dumps(results, indent=2))
except (OSError, ValueError, csv.Error) as error:
    parser.error(str(error))
