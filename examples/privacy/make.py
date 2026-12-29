"""Create a synthetic Shop.app with gaps in its privacy manifests."""
import plistlib
import sys
from pathlib import Path

app = Path(sys.argv[1]) / "Shop.app"


def binary(path, *symbols):
    """Write a Mach-O magic number and a symbol string table. Never executed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes.fromhex("cffaedfe") + b"\0" + b"".join(s.encode() + b"\0" for s in symbols))


def manifest(folder, **categories):
    folder.mkdir(parents=True, exist_ok=True)
    entries = [dict(NSPrivacyAccessedAPIType="NSPrivacyAccessedAPICategory" + name,
                    NSPrivacyAccessedAPITypeReasons=reasons) for name, reasons in categories.items()]
    (folder / "PrivacyInfo.xcprivacy").write_bytes(plistlib.dumps(dict(NSPrivacyAccessedAPITypes=entries)))


binary(app / "Shop", "_OBJC_CLASS_$_NSUserDefaults", "_mach_absolute_time", "_NSFileModificationDate")
manifest(app, UserDefaults=["CA92.1"], SystemBootTime=["CA92.1"])
manifest(app / "Cache_Cache.bundle", FileTimestamp=["C617.1"])
binary(app / "Frameworks/Analytics.framework/Analytics", "_statfs")
binary(app / "PlugIns/Widget.appex/Widget", "_OBJC_CLASS_$_NSUserDefaults")
manifest(app / "PlugIns/Widget.appex", UserDefaults=["1C8F.1"])
