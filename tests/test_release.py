import json
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
CHECK = "audit-ios-deployment/scripts/check.py"
COMPARE = "triage-store-upload/scripts/compare.py"
INSPECT = "recover-test-report/scripts/inspect.py"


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
