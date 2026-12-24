"""Test provenance and local HTML structure without generating audio."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts.package_poc01_local import PAGE, STYLE, SCRIPTS, OUTPUT, embed, package


class Poc01LocalPackageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = Path(__file__).resolve().parents[1]

    def test_reproducible_from_committed_bytes(self):
        a, b = self.root / "a", self.root / "b"
        first = package(self.source, a)
        self.assertEqual(first, package(self.source, b))
        for name in (OUTPUT, "provenance.json"):
            self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())
        page = (a / OUTPUT).read_bytes()
        self.assertIn(b"Local preview; not a release", page)
        self.assertIn(b"connect-src 'none'", page)
        self.assertNotIn(b"<script defer src=", page)
        self.assertNotIn(b'<link rel="stylesheet"', page)
        for path in (STYLE, *SCRIPTS):
            data = subprocess.check_output(["git", "-C", self.source,
                                            "show", f"{first['commit']}:{path}"])
            self.assertIn(data, page)

    def test_destination_cannot_be_reused(self):
        with self.assertRaises(FileExistsError):
            package(self.source, self.root)

    def test_raw_text_closing_marker_is_rejected(self):
        assets = {path: (self.source / path).read_bytes() for path in (PAGE, STYLE, *SCRIPTS)}
        assets[SCRIPTS[0]] += b"</sCrIpT \n>"
        with self.assertRaisesRegex(ValueError, "unsafe to inline"):
            embed(assets)
