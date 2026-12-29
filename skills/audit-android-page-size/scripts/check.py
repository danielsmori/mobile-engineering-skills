"""Check 64-bit Android native libraries for 16 KB page size support."""
import argparse
import io
import json
import re
import struct
import zipfile
from pathlib import Path

PAGE = 0x4000
LOAD, RELRO = 1, 0x6474E552
WRITABLE = 2
NAME = re.compile(r"(?:^|/)(?:lib|jni)/([^/]+)/[^/]+\.so$")
ABIS = {183: "arm64-v8a", 62: "x86_64"}


def inspect(stream):
    """Return (abi, issues) or None when the file is not a 64-bit Android ELF."""
    header = stream.read(64)
    if header[:4] != b"\x7fELF" or len(header) < 20:
        raise ValueError("not an ELF file")
    if header[4] != 2 or header[5] != 1:
        return None
    if len(header) < 64:
        raise ValueError("truncated ELF header")
    abi = ABIS.get(struct.unpack_from("<H", header, 18)[0])
    if abi is None:
        return None
    offset = struct.unpack_from("<Q", header, 32)[0]
    size, count = struct.unpack_from("<HH", header, 54)
    if size < 56 or not count:
        raise ValueError("missing program headers")
    stream.seek(offset)
    table = stream.read(size * count)
    if len(table) < size * count:
        raise ValueError("truncated program headers")
    loads, relros = [], []
    for index in range(count):
        kind, flags, _, start, _, _, length, align = struct.unpack_from(
            "<IIQQQQQQ", table, index * size)
        if kind == LOAD:
            loads.append((start, start + length, flags, align))
        elif kind == RELRO:
            relros.append((start, start + length))
    if not loads:
        raise ValueError("no LOAD segments")
    issues = []
    if any(align < PAGE for *_, align in loads):
        issues.append("load-alignment")
    for start, end in relros:
        # Writable data after RELRO on the same 16 KB page becomes read-only.
        if end % PAGE and any(low <= start < high and flags & WRITABLE and high > end
                              for low, high, flags, _ in loads):
            issues.append("relro-end")
            break
    return abi, issues


def data_offset(raw, entry):
    raw.seek(entry.header_offset)
    local = raw.read(30)
    if local[:4] != b"PK\x03\x04":
        raise ValueError("invalid local header")
    return entry.header_offset + 30 + sum(struct.unpack_from("<HH", local, 26))


def libraries(path):
    """Yield (name, stream, packaging issue)."""
    if path.is_dir():
        for file in sorted(path.rglob("*.so")):
            with file.open("rb") as stream:
                yield str(file.relative_to(path)), stream, None
    elif path.suffix == ".so":
        with path.open("rb") as stream:
            yield path.name, stream, None
    else:
        with path.open("rb") as raw, zipfile.ZipFile(raw) as archive:
            for entry in archive.infolist():
                if not NAME.search(entry.filename):
                    continue
                # Only an APK is mapped directly. Play repackages AAB and AAR contents.
                stored = path.suffix == ".apk" and entry.compress_type == zipfile.ZIP_STORED
                shifted = stored and data_offset(raw, entry) % PAGE
                yield (entry.filename, io.BytesIO(archive.read(entry)),
                       "zip-offset" if shifted else None)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("path", type=Path, help="APK, AAB, AAR, .so file or a folder of .so files")
args = parser.parse_args()
try:
    if not args.path.is_dir() and args.path.suffix not in (".apk", ".aab", ".aar", ".so"):
        parser.error("Expected an APK, AAB, AAR, .so file or folder")
    checked, skipped, findings = 0, 0, []
    for name, stream, packaging in libraries(args.path):
        try:
            result = inspect(stream)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from None
        if result is None:
            skipped += 1
            continue
        checked += 1
        abi, issues = result
        if packaging:
            issues.append(packaging)
        if issues:
            findings.append(dict(library=name, abi=abi, issues=issues))
    print(json.dumps(dict(checked=checked, skipped_other_abi=skipped, findings=findings), indent=2))
except (OSError, ValueError, zipfile.BadZipFile, struct.error) as error:
    parser.error(str(error))
