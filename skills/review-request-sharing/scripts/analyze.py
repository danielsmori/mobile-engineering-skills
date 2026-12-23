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
    active = {}
    scopes = {}
    closed = set()
    for line, flight, caller, scope, event in rows("flight caller scope event", "join leave cancel finish"):
        if flight in closed:
            raise ValueError(f"Closed flight at line {line}")
        members = active.setdefault(flight, {})
        if event == "join":
            if caller in members or "-" in (caller, scope):
                raise ValueError(f"Invalid subscriber at line {line}")
            if scopes.setdefault(flight, scope) != scope:
                findings.append(dict(line=line, flight=flight, issue="mixed-scope"))
            members[caller] = scope
        elif event == "leave":
            if members.get(caller) != scope:
                raise ValueError(f"Unmatched departure at line {line}")
            del members[caller]
        else:
            if (caller, scope) != ("-", "-") or flight not in scopes:
                raise ValueError(f"Invalid terminal event at line {line}")
            if event == "cancel" and members:
                findings.append(dict(line=line, flight=flight, issue="live-cancellation",
                                     remaining=len(members)))
            closed.add(flight)


try:
    analyze()
except (OSError, csv.Error, ValueError) as error:
    parser.error(str(error))
print(json.dumps(findings, indent=2))
