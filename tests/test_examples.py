import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
EX = ROOT / "examples"


class Examples(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)

    def command(self, *args, ok=True):
        result = subprocess.run(args, cwd=self.path, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def inspect(self, name, ok=True):
        return self.command("swift", SKILLS / "triage-snapshot/scripts/inspect.swift",
                            "base.png", name, ok=ok)

    def test_profiles(self):
        self.command("swift", EX / "snapshot/make.swift")
        a, b = json.loads(self.inspect("wide.png"))
        self.assertNotIn("unknown", [a["profile"], b["profile"]])
        self.assertNotEqual(a["profile"], b["profile"])

    def test_pixel_edit_is_invisible_to_metadata(self):
        self.command("swift", EX / "snapshot/make.swift")
        a, b = json.loads(self.inspect("edit.png"))
        self.assertEqual(a, b)
        self.assertNotEqual((self.path / "base.png").read_bytes(),
                            (self.path / "edit.png").read_bytes())

    def test_size_and_missing_file(self):
        self.command("swift", EX / "snapshot/make.swift")
        a, b = json.loads(self.inspect("large.png"))
        self.assertEqual((a["width"], b["width"]), (64, 128))
        self.inspect("missing.png", ok=False)

    def test_isolation(self):
        check = SKILLS / "migrate-generated-swift/scripts/check.sh"
        before = self.command("bash", check, EX / "generated/Before.swift", ok=False)
        self.assertIn("FAIL 6", before)
        self.assertIn("actor-isolated", before)
        after = self.command("bash", check, EX / "generated/After.swift")
        for mode in ("5", "6"):
            self.assertIn("PASS " + mode, after)

    def probe(self, source, value='"Ada"'):
        self.command("swiftc", SKILLS / "review-api-optionality/scripts/Probe.swift",
                     EX / "wire" / source, "-o", "probe")
        return dict(line.split(" -> ", 1) for line in
                    self.command("./probe", "nickname", value).splitlines())

    def test_synthesized(self):
        self.assertEqual(self.probe("Model.swift"),
                         dict(absent="{}", null="{}", value='{"nickname":"Ada"}'))

    def test_explicit(self):
        self.assertEqual(self.probe("Explicit.swift"),
                         dict(absent="{}", null='{"nickname":null}', value='{"nickname":"Ada"}'))

    def test_wrong_type(self):
        self.assertTrue(self.probe("Model.swift", "7")["value"].startswith("decode failed"))


if __name__ == "__main__":
    unittest.main()
