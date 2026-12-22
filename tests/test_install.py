import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Installation(unittest.TestCase):
    def test_client_selection_and_preservation(self):
        for client in ("claude", "codex", "both"):
            with self.subTest(client=client), tempfile.TemporaryDirectory() as folder:
                home = Path(folder)
                def install():
                    subprocess.run(["bash", ROOT / "install.sh", client], cwd=home,
                                   env=dict(os.environ, HOME=folder), check=True,
                                   stdout=subprocess.PIPE)
                install()
                for name, directory in (("claude", ".claude"), ("codex", ".agents")):
                    dest = home / directory / "skills"
                    if client not in (name, "both"):
                        self.assertFalse(dest.exists())
                        continue
                    for source in (ROOT / "skills").iterdir():
                        target = dest / source.name
                        for file in source.rglob("*"):
                            if file.is_file():
                                copy = target / file.relative_to(source)
                                self.assertEqual(file.read_bytes(), copy.read_bytes())
                    local = dest / "triage-snapshot/SKILL.md"
                    local.write_text("local edit")
                    install()
                    self.assertEqual(local.read_text(), "local edit")
