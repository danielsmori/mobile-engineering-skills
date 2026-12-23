"""Read an ordered, normalized trace and emit JSON findings."""
import argparse
import csv
import json

parser = argparse.ArgumentParser()
parser.add_argument("trace")
args = parser.parse_args()
findings = []


def rows(fields, events):
    with open(args.trace, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != fields.split():
            raise ValueError("Expected columns " + fields)
        for row in reader:
            if None in row or any(not (v or "").strip() for v in row.values()):
                raise ValueError(f"Invalid fields at line {reader.line_num}")
            if row["event"].strip() not in events.split():
                raise ValueError(f"Unknown event at line {reader.line_num}")
            yield (reader.line_num, *(row[k].strip() for k in reader.fieldnames))


def analyze():
    attempts = {}
    for line, attempt, event, owner in rows("attempt event owner", "failure cancel success alert"):
        if event != "alert":
            if attempt in attempts:
                raise ValueError(f"Repeated outcome at line {line}")
            attempts[attempt] = (event, line, [])
            continue
        if attempt not in attempts:
            raise ValueError(f"Alert before outcome at line {line}")
        outcome, _, owners = attempts[attempt]
        owners.append(owner)
        if len(owners) > 1 or outcome != "failure":
            issue = "duplicate" if len(owners) > 1 else "alert-after-" + outcome
            findings.append(dict(line=line, attempt=attempt, issue=issue, owners=owners.copy()))
    for attempt, (outcome, line, owners) in attempts.items():
        if outcome == "failure" and not owners:
            findings.append(dict(line=line, attempt=attempt, issue="check-inline-feedback"))


try:
    analyze()
except (OSError, csv.Error, ValueError) as error:
    parser.error(str(error))
print(json.dumps(findings, indent=2))
