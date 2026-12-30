import json
import plistlib
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
CHECK = "audit-ios-deployment/scripts/check.py"
COMPARE = "triage-store-upload/scripts/compare.py"
INSPECT = "recover-test-report/scripts/recover.py"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def run_tool(self, script, *args, reject=False):
        result = subprocess.run([sys.executable, ROOT / "skills" / script, *args],
                                cwd=self.folder, capture_output=True, text=True)
        if reject:
            self.assertEqual(result.returncode, 2, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_numeric_versions(self):
        d = EX / "deployment"
        result = self.run_tool(CHECK, d / "App.plist", d / "Payments.plist", d / "Support.plist")
        self.assertEqual([b["status"] for b in result["bundles"]], ["higher", "within"])

    def test_binary_and_unknown_minimum(self):
        host = self.folder / "Info.plist"
        host.write_bytes(plistlib.dumps({"MinimumOSVersion": "16"}, fmt=plistlib.FMT_BINARY))
        other = self.folder / "Other.plist"
        other.write_bytes(plistlib.dumps({}))
        self.assertEqual(self.run_tool(CHECK, host, other)["bundles"][0]["status"], "unknown")
        self.run_tool(CHECK, other, host, reject=True)

    def test_same_filename_across_locales(self):
        d = EX / "upload"
        rows = self.run_tool(COMPARE, d / "expected.csv", d / "observed.csv")
        self.assertEqual([r["status"] for r in rows], ["complete", "processing", "missing"])

    def test_duplicate_and_unexpected(self):
        expected = EX / "upload/expected.csv"
        observed = self.folder / "remote.csv"
        observed.write_text("locale,display,filename,state\nen-US,phone,01.png,FAILED\n"
                            "de,phone,01.png,complete\nfr-FR,phone,01.png,new\n")
        rows = self.run_tool(COMPARE, expected, observed)
        self.assertEqual({r["status"] for r in rows}, {"failed", "unknown", "unexpected", "missing"})
        observed.write_text(observed.read_text() + "de,phone,01.png,processing\n")
        self.run_tool(COMPARE, expected, observed, reject=True)

    def test_diagnostic_copy(self):
        report = self.folder / "broken.xml"
        data = subprocess.check_output([sys.executable, EX / "report/make.py"])
        report.write_bytes(data)
        copy = self.folder / "fixed.xml"
        result = self.run_tool(INSPECT, report, "--copy", copy)
        self.assertEqual(result["control_byte_offsets"], [data.index(b"\x1b")])
        self.assertEqual((result["cases"], result["failure"]), (2, 1))
        self.assertEqual(report.read_bytes(), data)
        self.assertEqual(self.run_tool(INSPECT, copy)["control_byte_offsets"], [])
        self.run_tool(INSPECT, report, "--copy", report, reject=True)
        self.assertEqual(report.read_bytes(), data)

    def test_invalid_xml_never_written(self):
        report = self.folder / "broken.xml"
        copy = self.folder / "fixed.xml"
        for data in [b"<testsuite>", b"<testsuite>\0</testsuite>",
                     b"<!DOCTYPE testsuite><testsuite/>", b"<unrelated/>"]:
            report.write_bytes(data)
            self.run_tool(INSPECT, report, "--copy", copy, reject=True)
            self.assertFalse(copy.exists())


class ToolCase(unittest.TestCase):
    """Run a helper in a temporary folder."""
    script = None

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def run_tool(self, *args, reject=False):
        result = subprocess.run([sys.executable, ROOT / "skills" / self.script, *args],
                                cwd=self.folder, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2 if reject else 0, result.stderr)
        return None if reject else json.loads(result.stdout)

    def make(self, script, target):
        subprocess.run([sys.executable, EX / script, target], check=True)


class PageSize(ToolCase):
    script = "audit-android-page-size/scripts/check.py"

    def library(self, *segments):
        """Build ELF headers from (type, flags, address, size, alignment)."""
        header = b"\x7fELF\x02\x01\x01" + bytes(9) + struct.pack(
            "<HHIQQQIHHHHHH", 3, 183, 1, 0, 64, 0, 0, 64, 56, len(segments), 0, 0, 0)
        path = self.folder / "libdemo.so"
        path.write_bytes(header + b"".join(
            struct.pack("<IIQQQQQQ", kind, flags, 0, start, start, size, size, align)
            for kind, flags, start, size, align in segments))
        return [i for f in self.run_tool(path)["findings"] for i in f["issues"]]

    def test_apk(self):
        apk = self.folder / "demo.apk"
        self.make("android/make.py", apk)
        result = self.run_tool(apk)
        self.assertEqual((result["checked"], result["skipped_other_abi"]), (5, 1))
        self.assertEqual({Path(f["library"]).name: f["issues"] for f in result["findings"]},
                         {"libold.so": ["load-alignment"], "libsneaky.so": ["relro-end"],
                          "libshifted.so": ["zip-offset"]})

    def test_bundle_ignores_zip_offsets(self):
        bundle = self.folder / "demo.aab"
        self.make("android/make.py", bundle)
        issues = [i for f in self.run_tool(bundle)["findings"] for i in f["issues"]]
        self.assertEqual(issues, ["load-alignment", "relro-end"])

    def test_documented_relro_cases(self):
        # Addresses follow the examples in the Android page size guide.
        code, relro = (1, 5, 0, 0xCFAF0, 0x4000), 0x6474E552
        self.assertEqual(self.library(code, (1, 6, 0xDFAF0, 0x4510, 0x4000),
                                      (relro, 4, 0xDFAF0, 0x1510, 1)), ["relro-end"])
        self.assertEqual(self.library(code, (1, 6, 0xDFAF0, 0x3510, 0x4000),
                                      (relro, 4, 0xDFAF0, 0x510, 1)), [])
        self.assertEqual(self.library(code, (1, 6, 0xDFAF0, 0x1510, 0x4000),
                                      (relro, 4, 0xDFAF0, 0x1510, 1)), [])
        self.assertEqual(self.library(code), [])

    def test_unreadable_library(self):
        path = self.folder / "libbad.so"
        for data in (b"", b"text", b"\x7fELF\x02\x01" + bytes(20)):
            path.write_bytes(data)
            self.run_tool(path, reject=True)


class PrivacyManifest(ToolCase):
    script = "audit-privacy-manifest/scripts/check.py"

    def test_each_bundle_answers_for_itself(self):
        self.make("privacy/make.py", self.folder)
        result = self.run_tool(self.folder / "Shop.app")
        found = {b["bundle"]: [(f["issue"], f["category"]) for f in b["findings"]] for b in result}
        self.assertEqual(found, {
            "Shop.app": [("reason-not-listed", "SystemBootTime"),
                         ("only-in-resource-bundle", "FileTimestamp"),
                         ("undeclared", "SystemBootTime")],
            "Shop.app/Frameworks/Analytics.framework": [("undeclared", "DiskSpace")]})

    def test_partial_symbol_names_do_not_match(self):
        app = self.folder / "Demo.app"
        app.mkdir()
        (app / "Demo").write_bytes(bytes.fromhex("cffaedfe") + b"\0_my_stat\0_statfs_cache\0")
        self.assertEqual(self.run_tool(app), [])

    def test_shared_symbols_accept_either_category(self):
        app = self.folder / "Demo.app"
        app.mkdir()
        (app / "Demo").write_bytes(bytes.fromhex("cffaedfe") + b"\0_getattrlist\0")
        self.assertEqual(self.run_tool(app)[0]["findings"][0]["category"], "FileTimestamp or DiskSpace")
        (app / "PrivacyInfo.xcprivacy").write_bytes(plistlib.dumps({"NSPrivacyAccessedAPITypes": [
            {"NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryDiskSpace",
             "NSPrivacyAccessedAPITypeReasons": ["E174.1"]}]}))
        self.assertEqual(self.run_tool(app), [])

    def test_selector_without_its_apple_class(self):
        app = self.folder / "Demo.app"
        app.mkdir()
        for selector, owner, category in (
                ("systemUptime", "NSProcessInfo", "SystemBootTime"),
                ("activeInputModes", "UITextInputMode", "ActiveKeyboards")):
            for names, issue in ((selector, "unconfirmed-selector"),
                                 (f"{selector}\0_OBJC_CLASS_$_{owner}", "undeclared")):
                with self.subTest(names=names):
                    (app / "Demo").write_bytes(bytes.fromhex("cffaedfe") + f"\0{names}\0".encode())
                    self.assertEqual(self.run_tool(app)[0]["findings"],
                                     [dict(issue=issue, category=category, symbols=[selector])])
        # A real C symbol in the same category still counts on its own.
        (app / "Demo").write_bytes(bytes.fromhex("cffaedfe") + b"\0systemUptime\0_mach_absolute_time\0")
        self.assertEqual(self.run_tool(app)[0]["findings"][0]["issue"], "undeclared")

    def test_rejects_other_input(self):
        self.run_tool(self.folder, reject=True)
        app = self.folder / "Demo.app"
        app.mkdir()
        (app / "PrivacyInfo.xcprivacy").write_text("not a plist")
        self.run_tool(app, reject=True)


class AppLinks(ToolCase):
    script = "debug-app-links/scripts/check.py"

    def apple(self, url, domain="applinks:www.example.com", app="ABCDE12345.com.example.shop",
              file=EX / "links/apple-app-site-association"):
        return self.run_tool("apple", file, "--app-id", app, "--domain", domain, "--url", url)

    def test_first_rule_wins(self):
        for path, route in (("/help/orders/42", "excluded"), ("/item/7?id=9", "allowed"),
                            ("/item/7", "no-match"), ("/item/7?id=", "no-match"),
                            ("/Item/7?id=9", "no-match")):
            with self.subTest(path=path):
                result = self.apple("https://www.example.com" + path)
                self.assertEqual((result["route"], result["issues"]), (route, []))
                self.assertIs(result["opens_app"], route == "allowed")

    def test_entitlement_and_identity(self):
        url = "https://www.example.com/item/7?id=9"
        self.assertEqual(self.apple(url, "applinks:*.example.com")["expected_file"],
                         "https://example.com/.well-known/apple-app-site-association")
        other = self.apple(url, "applinks:example.com")
        self.assertEqual((other["opens_app"], other["route"], other["issues"]),
                         (False, "allowed", ["host-not-in-entitlement www.example.com"]))
        for bad in ("applinks:https://www.example.com", "applinks:www.example.com:8080",
                    "applinks:www.example.com/"):
            self.assertEqual(self.apple(url, bad)["issues"][0], "malformed-entitlement " + bad)
        self.assertEqual(self.apple(url, app="com.example.shop")["issues"],
                         ["app-id-not-listed com.example.shop"])

    def test_legacy_paths_and_unsupported_rules(self):
        file = self.folder / "association"
        entry = {"appID": "T.app", "paths": ["NOT /a/*", "*"]}
        file.write_text(json.dumps({"applinks": {"details": [entry]}}))
        self.assertEqual(self.apple("https://www.example.com/a/1", app="T.app", file=file)["route"], "excluded")
        self.assertEqual(self.apple("https://www.example.com/b", app="T.app", file=file)["route"], "allowed")
        entry = {"appIDs": ["T.app"], "components": [{"/": "/$(lang)/*"}]}
        file.write_text(json.dumps({"applinks": {"details": [entry]}}))
        self.assertEqual(self.apple("https://www.example.com/en/1", app="T.app", file=file)["route"],
                         "undetermined")

    def test_substitution_variables(self):
        file = self.folder / "association"
        rules = [{"/": "/$(lang)/deals/*"}, {"/": "/$(food)/menu"}, {"/": "/v$(digit)/*", "exclude": True},
                 {"/": "/$(region)/shop"}, {"/": "/a/*", "percentEncoded": False, "?": {"id": "1"}},
                 {"/": "/store/*"}]
        file.write_text(json.dumps({"applinks": {
            "substitutionVariables": {"food": ["pizza", "taco*"], "region": ["br"]},
            "details": [{"appIDs": ["T.app"], "components": rules}]}}))
        for path, route in (
                # An unknown variable only matters when the rest of its rule fits.
                ("/store/1", "allowed"), ("/en/deals/1", "undetermined"), ("/en/offers/1", "no-match"),
                ("/pizza/menu", "allowed"), ("/tacos/menu", "allowed"), ("/sushi/menu", "no-match"),
                ("/Pizza/menu", "no-match"), ("/v2/x", "excluded"), ("/vx/x", "no-match"),
                # Apple predefines region and does not say whether a file can redefine it.
                ("/br/shop", "undetermined"),
                ("/a/b", "no-match"), ("/a/b?id=1", "undetermined"), ("/a/b?id=2&id=3", "no-match")):
            with self.subTest(path=path):
                result = self.apple("https://www.example.com" + path, app="T.app", file=file)
                self.assertEqual(result["route"], route)
                self.assertIs(result["opens_app"], {"allowed": True, "undetermined": None}.get(route, False))

    def test_android_identity(self):
        def android(package, digest, reject=False):
            result = self.run_tool("android", EX / "links/assetlinks.json", "--package", package,
                                   "--sha256", digest, reject=reject)
            return result and result["issues"]
        self.assertEqual(android("com.example.shop", "a1" * 32), [])
        self.assertEqual(android("com.example.shop", "B2" * 32), ["fingerprint-not-listed"])
        self.assertEqual(android("com.example.other", "A1" * 32), ["package-not-listed com.example.other"])
        android("com.example.shop", "A1", reject=True)


class FlakyTests(ToolCase):
    script = "triage-flaky-tests/scripts/compare.py"

    def test_three_runs(self):
        result = self.run_tool(*(EX / f"flaky/run-{n}.xml" for n in (1, 2, 3)))
        self.assertEqual({t["name"]: t["status"] for t in result["tests"]},
                         {"badge": "mixed", "expiredToken": "always-failed",
                          "resume": "absent-in-some-runs"})
        self.assertEqual(result["counts"]["always-passed"], 1)

    def test_retry_inside_one_run(self):
        for name, body in (("a", '<testcase name="t"><failure/></testcase><testcase name="t"/>'),
                           ("b", '<testcase name="t"><flakyFailure message="x"/></testcase>')):
            run = self.folder / name
            run.mkdir()
            (run / "TEST-one.xml").write_text(f"<testsuite>{body}</testsuite>")
            (run / "other.xml").write_text("<coverage/>")
            clean = self.folder / "clean.xml"
            clean.write_text('<testsuite><testcase name="t"/></testsuite>')
            self.assertEqual(self.run_tool(run, clean)["counts"], {"mixed": 1})

    def test_truncated_run_is_set_aside(self):
        broken = self.folder / "run-4"
        broken.mkdir()
        (broken / "one.xml").write_text('<testsuite><testcase name="only-here"/></testsuite>')
        (broken / "two.xml").write_text('<testsuite><testcase name="t">')
        runs = [EX / f"flaky/run-{n}.xml" for n in (1, 2, 3)]
        result = self.run_tool(runs[0], broken, runs[1], runs[2])
        self.assertEqual(result["compared"], [str(run) for run in runs])
        self.assertEqual([(i["run"], Path(i["file"]).name) for i in result["incomplete"]],
                         [(str(broken), "two.xml")])
        clean = self.run_tool(*runs)
        self.assertEqual(clean["incomplete"], [])
        self.assertEqual((result["counts"], result["tests"]), (clean["counts"], clean["tests"]))

    def test_needs_comparable_reports(self):
        self.run_tool(EX / "flaky/run-1.xml", reject=True)
        broken = self.folder / "broken.xml"
        for text in ("<testsuite>", "<coverage/>", "<!DOCTYPE testsuite><testsuite/>"):
            broken.write_text(text)
            self.run_tool(EX / "flaky/run-1.xml", broken, reject=True)
