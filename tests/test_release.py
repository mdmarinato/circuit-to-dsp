"""Keep the downloadable package and Studio on the same release."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTest(unittest.TestCase):
    def test_release_identity(self):
        version = json.loads((ROOT / "package.json").read_text())["version"]
        lock = json.loads((ROOT / "package-lock.json").read_text())
        self.assertEqual(version, lock["version"])
        self.assertEqual(version, lock["packages"][""]["version"])
        repo = "https://github.com/mdmarinato/circuit-to-dsp"
        release_url = f"{repo}/releases/tag/v{version}"
        # The published Studio is unchanged and can keep its historical redirect.
        studio_release_url = f"https://github.com/mdmarinato/circuit2dsp/releases/tag/v{version}"
        studio = (ROOT / "web/circuit-studio.html").read_text()
        self.assertIn(f'<title>Circuit2DSP {version} ', studio)
        self.assertIn(f'href="{studio_release_url}"', studio)
        for page in ("workbench.html", "lab.html.in", "monotron.html"):
            text = (ROOT / "web" / page).read_text()
            self.assertIn(f"Circuit2DSP {version}", text)
        for page in ("circuit-studio.html", "music.js", "music-worklet.js"):
            text = (ROOT / "web" / page).read_text()
            versions = re.findall(r"\.(?:js|css)\?v=([\w.-]+)", text)
            self.assertEqual(set(versions), {version}, page)
        readme = (ROOT / "README.md").read_text()
        self.assertIn(f"]({release_url})", readme)
        notes = (ROOT / "downloads" / f"v{version}" / "README.md").read_text()
        download = f"{repo}/releases/download/v{version}"
        archive = f"{download}/circuit2dsp-{version}.tar.gz"
        zip_url = f"{download}/circuit2dsp-{version}.zip"
        self.assertIn(f"]({zip_url})", readme)
        self.assertIn(f"]({zip_url})", notes)
        self.assertIn(f"]({archive})", readme)
        self.assertIn(f"]({download}/SHA256SUMS.txt)", readme)
        self.assertIn(f"]({archive})", notes)
        for asset in ("poc-00.html", "SHA256SUMS.txt"):
            self.assertIn(f"]({download}/{asset})", notes)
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
