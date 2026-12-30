"""Check downloaded universal link and Android App Link association files offline."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

HANDLE = "delegate_permission/common.handle_all_urls"


# Apple's predefined variables. The code lists behind lang and region are not evaluated.
LETTERS = {"alpha": "[A-Za-z]", "upper": "[A-Z]", "lower": "[a-z]", "alnum": "[A-Za-z0-9]",
           "digit": "[0-9]", "xdigit": "[0-9A-Fa-f]"}
PREDEFINED = {*LETTERS, "lang", "region"}


class Undetermined(Exception):
    """The deciding rule uses a feature this helper does not evaluate."""


def wildcard(pattern):
    return "".join({"*": ".*", "?": "."}.get(c, re.escape(c)) for c in pattern)


def fits(pattern, value, sensitive=True, variables=None):
    """Return True or False, or None when an unevaluated variable decides."""
    variables, known, regex = variables or {}, True, ""
    for index, part in enumerate(re.split(r"\$\(([^$()]*)\)", pattern)):
        if index % 2 == 0:
            regex += wildcard(part)
        elif part in LETTERS and part not in variables:
            regex += LETTERS[part]
        elif part in variables and part not in PREDEFINED:
            regex += "(?:" + "|".join(map(wildcard, variables[part])) + ")"
        else:
            # Apple does not say whether a file can redefine a predefined name.
            known, regex = False, regex + ".*"
    matched = re.fullmatch(regex, value, re.S if sensitive else re.S | re.I) is not None
    return matched if known or not matched else None


def rooted(pattern):
    return pattern if pattern[:1] in ("/", "*", "?", "") else "/" + pattern


def component_matches(rule, url, variables):
    sensitive = rule.get("caseSensitive", True)
    checks = []
    if "/" in rule:
        checks.append(None if rule.get("percentEncoded") is False else
                      fits(rooted(rule["/"]), url.path or "/", sensitive, variables))
    if "#" in rule:
        checks.append(fits(rule["#"], url.fragment, sensitive, variables))
    query = rule.get("?")
    if isinstance(query, str):
        checks.append(fits(query, url.query, sensitive, variables))
    elif isinstance(query, dict):
        items = [part.partition("=")[::2] for part in url.query.split("&") if part]
        for name, pattern in query.items():
            found = [fits(pattern, v, sensitive, variables) for k, v in items if k == name]
            # Repeated items are only certain when none of them fits.
            checks.append(found[0] if len(found) == 1 else None if any(f is not False for f in found)
                          else False)
    if False in checks:
        return False
    if None in checks:
        raise Undetermined("cannot evaluate rule " + json.dumps(rule))
    return True


def route(entries, defaults, url, variables):
    """The first matching rule wins, including exclusions."""
    for entry in entries:
        if "components" in entry:
            for rule in entry["components"]:
                if component_matches({**defaults, **entry.get("defaults", {}), **rule}, url, variables):
                    return ("excluded" if rule.get("exclude") else "allowed"), rule
        else:
            for path in entry.get("paths", []):
                excluded = path.startswith("NOT ")
                if fits(rooted(path[4:] if excluded else path), url.path or "/"):
                    return ("excluded" if excluded else "allowed"), path
    return "no-match", None


def apple(args):
    data = json.loads(args.file.read_text(encoding="utf-8-sig"))
    url, issues, report = urlsplit(args.url), [], {"opens_app": False}
    host = (url.hostname or "").lower()
    claim = None
    for value in args.domain:
        service, _, domain = value.partition(":")
        name = domain.partition("?mode=")[0].lower()
        if service != "applinks" or not re.fullmatch(r"(?:\*\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+", name):
            issues.append("malformed-entitlement " + value)
        elif name == host:
            claim = host
        elif name.startswith("*.") and host.endswith(name[1:]):
            claim = claim or name[2:]
    if claim:
        report["expected_file"] = f"https://{claim}/.well-known/apple-app-site-association"
    else:
        issues.append("host-not-in-entitlement " + host)
    links = data.get("applinks", {})
    entries = []
    for entry in links.get("details", []):
        if {"appID", "paths"} & entry.keys() and {"appIDs", "components"} & entry.keys():
            issues.append("mixed-legacy-and-current-keys")
        if args.app_id in entry.get("appIDs", []) + [entry.get("appID")]:
            entries.append(entry)
    if not entries:
        issues.append("app-id-not-listed " + args.app_id)
    try:
        report["route"], report["rule"] = route(entries, links.get("defaults", {}), url,
                                                links.get("substitutionVariables", {}))
    except Undetermined as reason:
        report["route"], report["rule"] = "undetermined", str(reason)
    if claim:
        report["opens_app"] = {"allowed": True, "undetermined": None}.get(report["route"], False)
    return dict(report, issues=issues)


def digest(value):
    return re.sub(r"[^0-9A-F]", "", value.upper())


def android(args):
    if len(digest(args.sha256)) != 64:
        raise ValueError("Expected a SHA-256 certificate fingerprint")
    data = json.loads(args.file.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of statements")
    issues, matches = [], []
    for statement in data:
        target = statement.get("target", {})
        if target.get("namespace") == "android_app" and target.get("package_name") == args.package:
            matches.append(statement)
    linked = [s for s in matches if HANDLE in s.get("relation", [])]
    if not matches:
        issues.append("package-not-listed " + args.package)
    elif not linked:
        issues.append("missing-relation " + HANDLE)
    elif not any(digest(args.sha256) == digest(f) for s in linked
                 for f in s["target"].get("sha256_cert_fingerprints", [])):
        issues.append("fingerprint-not-listed")
    return dict(statements=len(matches), issues=issues)


parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest="platform", required=True)
ios = commands.add_parser("apple")
ios.add_argument("file", type=Path)
ios.add_argument("--app-id", required=True, help="PREFIX.bundle.id from the signed build")
ios.add_argument("--domain", required=True, action="append", help="entitlement value, repeatable")
ios.add_argument("--url", required=True)
ios.set_defaults(run=apple)
droid = commands.add_parser("android")
droid.add_argument("file", type=Path)
droid.add_argument("--package", required=True)
droid.add_argument("--sha256", required=True, help="certificate of the installed build")
droid.set_defaults(run=android)
args = parser.parse_args()
try:
    print(json.dumps(args.run(args), indent=2))
except (OSError, ValueError, AttributeError, TypeError) as error:
    parser.error(f"{args.file}: {error}")
