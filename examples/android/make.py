"""Write a small synthetic APK whose libraries fail for different reasons."""
import struct
import sys
import zipfile

PAGE = 0x4000


def elf(align, relro_end=None, bits=2, machine=183):
    """Build headers only. The result is never executed."""
    data = 0x8000
    rows = [(1, 5, 0, 0x1000, align), (1, 6, data, 0x5000, align)]
    if relro_end:
        rows.append((0x6474E552, 4, data, relro_end - data, 1))
    ident = b"\x7fELF" + bytes([bits, 1, 1]) + bytes(9)
    header = ident + struct.pack("<HHIQQQIHHHHHH", 3, machine, 1, 0, 64, 0, 0,
                                 64, 56, len(rows), 0, 0, 0)
    return header + b"".join(struct.pack("<IIQQQQQQ", kind, flags, start, start, start,
                                         size, size, alignment)
                             for kind, flags, start, size, alignment in rows)


def add(archive, name, body, shift=0, compress=False):
    entry = zipfile.ZipInfo(name)
    if compress:
        entry.compress_type = zipfile.ZIP_DEFLATED
    else:
        start = archive.fp.tell() + 30 + len(name)
        padding = (shift - start) % PAGE
        if 0 < padding < 4:
            padding += PAGE
        if padding:
            entry.extra = struct.pack("<HH", 0xD935, padding - 4) + bytes(padding - 4)
    archive.writestr(entry, body)


with zipfile.ZipFile(sys.argv[1], "w") as archive:
    add(archive, "lib/arm64-v8a/libready.so", elf(PAGE, 0xC000))
    add(archive, "lib/arm64-v8a/libold.so", elf(0x1000))
    add(archive, "lib/arm64-v8a/libsneaky.so", elf(PAGE, 0x9000))
    add(archive, "lib/arm64-v8a/libshifted.so", elf(PAGE), shift=0x1000)
    add(archive, "lib/arm64-v8a/libpacked.so", elf(PAGE), compress=True)
    add(archive, "lib/armeabi-v7a/libold.so", elf(0x1000, bits=1, machine=40))
