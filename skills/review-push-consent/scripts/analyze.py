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
    state = {}
    for line, session, event in rows("session event", "grant revoke apns register"):
        if event in ("grant", "revoke"):
            state[session] = event
        elif event == "register" and state.get(session) != "grant":
            issue = "after-revoke" if session in state else "consent-unknown"
            findings.append(dict(line=line, session=session, issue=issue))


try:
    analyze()
except (OSError, csv.Error, ValueError) as error:
    parser.error(str(error))
print(json.dumps(findings, indent=2))
