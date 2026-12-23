import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TRACES = ROOT / "examples/traces"
SKILLS = {"push": "review-push-consent", "purchases": "review-purchase-errors",
          "requests": "review-request-sharing"}


class Traces(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        subprocess.run(["bash", ROOT / "install.sh", "both"], check=True,
                       env=dict(os.environ, HOME=tmp.name), stdout=subprocess.DEVNULL)

    def replay(self, kind, body=None, reject=False):
        fixture = TRACES / (kind + ".csv")
        if body is not None:
            header = fixture.read_text().splitlines()[0]
            fixture = self.home / "input.csv"
            fixture.write_text(header + "\n" + body)
        results = []
        for client in (".agents", ".claude"):
            script = self.home / client / "skills" / SKILLS[kind] / "scripts/analyze.py"
            run = subprocess.run([sys.executable, script, fixture], cwd=self.home,
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2 if reject else 0, run.stderr)
            if not reject:
                results.append(json.loads(run.stdout))
        if results:
            self.assertEqual(*results)
            return results[0]

    def test_consent_scope(self):
        self.assertEqual(self.replay("push"), [
            dict(line=3, session="cold", issue="consent-unknown"),
            dict(line=8, session="cold", issue="after-revoke")])

    def test_callback_before_grant(self):
        self.assertEqual(self.replay("push", "a,apns\na,grant\na,register\n"), [])

    def test_alert_owners(self):
        rows = self.replay("purchases")
        self.assertEqual(rows[0]["owners"], ["sdk", "app"])
        self.assertEqual([r["issue"] for r in rows],
                         ["duplicate", "alert-after-cancel", "check-inline-feedback"])

    def test_single_presenter_and_silent_cancel(self):
        self.assertEqual(self.replay("purchases", "a,failure,sdk\na,alert,app\nb,cancel,sdk"), [])

    def test_partial_departure(self):
        rows = self.replay("requests")
        self.assertEqual([r["issue"] for r in rows], ["mixed-scope", "live-cancellation"])
        self.assertEqual(rows[1]["remaining"], 1)

    def test_normal_completion(self):
        self.assertEqual(self.replay("requests", "f,a,x,join\nf,b,x,join\nf,a,x,leave\nf,-,-,finish"), [])

    def test_bad_sequences(self):
        for kind, body in [("push", "a,unknown"), ("purchases", "a,alert,sdk"),
                           ("requests", "f,a,x,leave"), ("requests", "f,a,x,join\nf,-,-,finish\nf,b,x,join")]:
            with self.subTest(body=body):
                self.replay(kind, body, reject=True)
