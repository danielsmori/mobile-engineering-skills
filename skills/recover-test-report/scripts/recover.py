"""Inspect UTF-8 JUnit reports and optionally save a validated diagnostic copy."""
import argparse
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument("report", type=Path)
parser.add_argument("--copy", type=Path)
args = parser.parse_args()
try:
    data = args.report.read_bytes()
    text = data.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "\0" in text:
        parser.error("DTD or NUL detected. Check encoding and report source.")
    if re.search(r"""<\?xml\s+[^?]*encoding\s*=\s*['"](?!utf-8['"])""", text, re.I):
        parser.error("Only UTF-8 reports are supported")
    controls = re.compile(rb"[\x01-\x08\x0b\x0c\x0e-\x1f]")
    offsets = [match.start() for match in controls.finditer(data)]
    cleaned = controls.sub(b"\xef\xbf\xbd", data)
    root = ET.fromstring(cleaned)
    if root.tag not in ("testsuite", "testsuites"):
        parser.error("Expected an unnamespaced JUnit suite")
    cases = list(root.iter("testcase"))
    counts = {tag: sum(case.find(tag) is not None for case in cases)
              for tag in ("failure", "error", "skipped")}
    if args.copy:
        with args.copy.open("xb") as output:
            output.write(cleaned)
    print(json.dumps(dict(control_byte_offsets=offsets, cases=len(cases), **counts)))
except (OSError, ValueError, ET.ParseError) as error:
    parser.error(str(error))
