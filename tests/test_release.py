"""Keep the downloadable package and Studio on the same release."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def test_release_identity(self):
        version = json.loads((ROOT / "package.json").read_text())["version"]
        lock = json.loads((ROOT / "package-lock.json").read_text())
        self.assertEqual(version, lock["version"])
        self.assertEqual(version, lock["packages"][""]["version"])
        url = f"https://github.com/mdmarinato/circuit2dsp/releases/tag/v{version}"
        studio = (ROOT / "web/circuit-studio.html").read_text()
        self.assertIn(f'<title>Circuit2DSP {version} ', studio)
        self.assertIn(f'href="{url}"', studio)
        readme = (ROOT / "README.md").read_text()
        self.assertIn(url, readme)
        notes = (ROOT / "downloads" / f"v{version}" / "README.md").read_text()
        download = f"https://github.com/mdmarinato/circuit2dsp/releases/download/v{version}"
        archive = f"{download}/circuit2dsp-{version}.tar.gz"
        self.assertIn(archive, readme)
        self.assertIn(f"{download}/SHA256SUMS.txt", readme)
        self.assertIn(archive, notes)
        for asset in ("poc-00.html", "SHA256SUMS.txt"):
            self.assertIn(f"{download}/{asset}", notes)
        for guide in ("install", "controls", "build"):
            path = f"docs/{guide}.md"
            self.assertTrue((ROOT / path).is_file())
            self.assertIn(path, readme)
            self.assertIn(path, notes)

    def test_studio_audit_links(self):
        record = json.loads((ROOT / "database/circuits/bmc011/record.json").read_text())
        readme = (ROOT / "README.md").read_text()
        for link in (record["readme"], record["validation"]["pin_audit"]["evidence"]):
            path, anchor = link.split("#")
            self.assertEqual(path, "README.md")
            self.assertIn(f'<a name="{anchor}"></a>', readme)
