"""Compare JUnit XML from repeated runs of the same commit."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

RETRIES = ("flakyFailure", "flakyError", "rerunFailure", "rerunError")


def local(element):
    return element.tag.rsplit("}", 1)[-1]


def outcomes(case):
    """Return every outcome recorded for one testcase, plus its first messages."""
    found, messages = set(), []
    for child in case:
        kind = local(child)
        if kind in ("failure", "error") or kind in RETRIES:
            found.add("fail")
            text = child.get("message") or child.text or ""
            messages.append(next((line.strip() for line in text.splitlines() if line.strip()),
                                 "no message")[:200])
        elif kind == "skipped":
            found.add("skip")
        if kind in ("flakyFailure", "flakyError"):
            found.add("pass")
    return found or {"pass"}, messages


def load(path):
    files = sorted(path.rglob("*.xml")) if path.is_dir() else [path]
    run, suites = {}, 0
    for file in files:
        data = file.read_bytes()
        if b"<!DOCTYPE" in data:
            raise ValueError(f"DTD found in {file}")
        try:
            root = ET.fromstring(data)
        except ET.ParseError as error:
            raise ValueError(f"{file}: {error}") from None
        if local(root) not in ("testsuite", "testsuites"):
            continue
        suites += 1
        for case in root.iter():
            if local(case) != "testcase":
                continue
            key = (case.get("classname", ""), case.get("name", ""))
            found, messages = outcomes(case)
            seen = run.setdefault(key, (set(), []))
            seen[0].update(found)
            seen[1].extend(messages)
    if not suites:
        raise ValueError(f"No JUnit suite in {path}")
    return run


def classify(results):
    present = [r for r in results if r]
    seen = set().union(*present)
    if {"pass", "fail"} <= seen:
        return "mixed"
    if seen == {"skip"}:
        return "skipped"
    if len(present) < len(results):
        return "absent-in-some-runs"
    if "skip" in seen:
        return "skipped-in-some-runs"
    return "always-failed" if "fail" in seen else "always-passed"


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("runs", type=Path, nargs="+", help="one JUnit file or folder per run")
args = parser.parse_args()
if len(args.runs) < 2:
    parser.error("Pass at least two runs of the same commit")
try:
    runs = [load(path) for path in args.runs]
    counts, tests = {}, []
    for key in sorted(set().union(*runs)):
        results = [run[key][0] if key in run else None for run in runs]
        status = classify(results)
        counts[status] = counts.get(status, 0) + 1
        if status in ("always-passed", "skipped"):
            continue
        messages = dict.fromkeys(m for run in runs if key in run for m in run[key][1])
        tests.append(dict(classname=key[0], name=key[1], status=status,
                          runs=["+".join(sorted(r)) if r else "absent" for r in results],
                          messages=list(messages)))
    print(json.dumps(dict(runs=len(runs), counts=counts, tests=tests), indent=2))
except (OSError, ValueError) as error:
    parser.error(str(error))
