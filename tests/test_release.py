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
        self.assertIn(url, (ROOT / "README.md").read_text())
        readme = (ROOT / "README.md").read_text()
        self.assertIn(f"## Release {version}", readme)
        notes = readme.split("<!-- release-start -->")[1].split("<!-- release-end -->")[0]
        self.assertIn("mdmarinato", notes)
        self.assertIn(f"circuit2dsp-{version}.tar.gz", notes)
