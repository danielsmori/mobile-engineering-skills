"""Compare built iOS bundle minimums with the host app."""
import argparse
import json
import plistlib
import re
from pathlib import Path


def minimum(path):
    with path.open("rb") as stream:
        info = plistlib.load(stream)
    if not isinstance(info, dict) or info.get("DTPlatformName", "iphoneos") != "iphoneos":
        return None
    value = str(info.get("MinimumOSVersion", ""))
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", value):
        parts = list(map(int, value.split(".")))
        return parts + [0] * (3 - len(parts))
    return None


parser = argparse.ArgumentParser()
parser.add_argument("host", type=Path)
parser.add_argument("embedded", type=Path, nargs="+")
args = parser.parse_args()
try:
    host = minimum(args.host)
    if host is None:
        parser.error("Expected an iOS host plist with a numeric MinimumOSVersion")
    results = []
    for path in args.embedded:
        version = minimum(path)
        status = "unknown" if version is None else "higher" if version > host else "within"
        results.append(dict(path=str(path), minimum=version, status=status))
    print(json.dumps(dict(host=host, bundles=results), indent=2))
except (OSError, ValueError, plistlib.InvalidFileException) as error:
    parser.error(str(error))
