"""Compare required reason API evidence in a built app with its privacy manifests."""
import argparse
import json
import plistlib
from pathlib import Path

PREFIX = "NSPrivacyAccessedAPICategory"
FILES, DISK = "FileTimestamp", "DiskSpace"
# Symbols and reasons from Apple's documentation, checked 2026-12-29.
SYMBOLS = {
    (FILES,): "_stat _fstat _fstatat _lstat _getattrlistbulk _NSFileCreationDate "
              "_NSFileModificationDate _NSURLContentModificationDateKey _NSURLCreationDateKey "
              "fileModificationDate",
    ("SystemBootTime",): "_mach_absolute_time systemUptime",
    (DISK,): "_statfs _statvfs _fstatfs _fstatvfs _NSFileSystemFreeSize _NSFileSystemSize "
             "_NSURLVolumeAvailableCapacityKey _NSURLVolumeAvailableCapacityForImportantUsageKey "
             "_NSURLVolumeAvailableCapacityForOpportunisticUsageKey _NSURLVolumeTotalCapacityKey",
    (FILES, DISK): "_getattrlist _fgetattrlist _getattrlistat",
    ("ActiveKeyboards",): "activeInputModes",
    ("UserDefaults",): "_OBJC_CLASS_$_NSUserDefaults",
}
# These selectors only count as evidence next to a reference to the Apple class that owns them.
SELECTOR_CLASSES = {"systemUptime": "_OBJC_CLASS_$_NSProcessInfo",
                    "activeInputModes": "_OBJC_CLASS_$_UITextInputMode"}
REASONS = {
    FILES: "DDA9.1 C617.1 3B52.1 0A2A.1",
    "SystemBootTime": "35F9.1 8FFB.1 3D61.1",
    DISK: "85F4.1 E174.1 7D9E.1 B728.1",
    "ActiveKeyboards": "3EC4.1 54BD.1",
    "UserDefaults": "CA92.1 1C8F.1 C56D.1 AC6B.1",
}
MAGIC = {bytes.fromhex(m) for m in ("cffaedfe", "cefaedfe", "cafebabe", "cafebabf")}
OWNERS = (".app", ".appex", ".framework")


def contains(data, name):
    return b"\0" + name.encode() + b"\0" in data


def owner(path, root):
    """Find the app, extension or framework that contains a file."""
    return next((p for p in path.parents if p.suffix in OWNERS and (p == root or root in p.parents)),
                root)


def manifest(path):
    """Return declared categories and problems in one manifest."""
    with path.open("rb") as stream:
        info = plistlib.load(stream)
    entries = info.get("NSPrivacyAccessedAPITypes", []) if isinstance(info, dict) else None
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ValueError(f"Unexpected manifest structure in {path}")
    declared, problems = set(), []
    for entry in entries:
        name = str(entry.get("NSPrivacyAccessedAPIType", ""))
        category = name[len(PREFIX):] if name.startswith(PREFIX) else None
        reasons = entry.get("NSPrivacyAccessedAPITypeReasons") or []
        if category not in REASONS:
            problems.append(dict(issue="unknown-category", value=name))
            continue
        unknown = [r for r in reasons if r not in REASONS[category].split()]
        if unknown:
            problems.append(dict(issue="reason-not-listed", category=category, value=unknown))
        if len(unknown) < len(reasons):
            declared.add(category)
        elif not reasons:
            problems.append(dict(issue="no-reason", category=category))
    return declared, problems


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("app", type=Path, help="built .app, .appex or .framework folder")
args = parser.parse_args()
try:
    root = args.app.resolve()
    if not root.is_dir() or root.suffix not in OWNERS:
        parser.error("Expected a built .app, .appex or .framework folder")
    bundles = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink()):
        found = bundles.setdefault(owner(path, root), dict(symbols={}, confirmed=set(), own=set(), nested={}, problems=[]))
        if path.name == "PrivacyInfo.xcprivacy":
            declared, problems = manifest(path)
            home = str(path.relative_to(root))
            found["problems"] += [dict(p, manifest=home) for p in problems]
            if path.parent.suffix == ".bundle":
                for category in declared:
                    found["nested"].setdefault(category, []).append(home)
            else:
                found["own"] |= declared
            continue
        with path.open("rb") as stream:
            if stream.read(4) not in MAGIC or path.name.startswith("libswift"):
                continue
            stream.seek(0)
            data = stream.read()
        for categories, names in SYMBOLS.items():
            hits = [n for n in names.split() if contains(data, n)]
            if hits:
                found["symbols"].setdefault(categories, set()).update(hits)
            if any(n not in SELECTOR_CLASSES or contains(data, SELECTOR_CLASSES[n]) for n in hits):
                found["confirmed"].add(categories)
    results = []
    for home, found in bundles.items():
        findings = list(found["problems"])
        for categories, names in found["symbols"].items():
            if found["own"].intersection(categories):
                continue
            nested = sorted({m for c in categories for m in found["nested"].get(c, [])})
            issue = "undeclared" if categories in found["confirmed"] else "unconfirmed-selector"
            finding = dict(issue="only-in-resource-bundle" if nested else issue,
                           category=" or ".join(categories), symbols=sorted(names))
            findings.append(dict(finding, manifests=nested) if nested else finding)
        if findings:
            results.append(dict(bundle=str(home.relative_to(root.parent)), findings=findings))
    print(json.dumps(results, indent=2))
except (OSError, ValueError, plistlib.InvalidFileException) as error:
    parser.error(str(error))
