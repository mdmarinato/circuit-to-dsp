"""Test provenance and local HTML structure without generating audio."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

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

    def test_failed_manifest_write_does_not_leave_an_incomplete_bundle(self):
        dest = self.root / "failed"
        write_text = Path.write_text

        def fail_write(path, text, **kwargs):
            if path.name == "provenance.json":
                write_text(path, '{"truncated":', **kwargs)
                raise OSError("simulated manifest write failure")
            return write_text(path, text, **kwargs)

        with patch.object(Path, "write_text", fail_write):
            with self.assertRaisesRegex(OSError, "manifest write failure"):
                package(self.source, dest)
        self.assertEqual(list(self.root.iterdir()), [])
        package(self.source, dest)  # The same destination can be retried.
        self.assertTrue((dest / OUTPUT).is_file())

    def test_failed_install_leaves_no_final_files(self):
        dest = self.root / "failed"
        rename = Path.rename

        def fail_install(path, target):
            if path.name == OUTPUT:
                raise OSError("simulated HTML install failure")
            return rename(path, target)

        with patch.object(Path, "rename", fail_install):
            with self.assertRaisesRegex(OSError, "HTML install failure"):
                package(self.source, dest)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_dirty_working_copy_is_not_packaged(self):
        source = self.root / "source"
        subprocess.run(["git", "init", "-q", str(source)], check=True)
        for path in (PAGE, STYLE, *SCRIPTS):
            destination = source / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((self.source / path).read_bytes())
        subprocess.run(["git", "-C", source, "add", "."], check=True)
        subprocess.run(["git", "-C", source, "-c", "user.name=POC-01 fixture", "-c",
                        "user.email=fixture@example.invalid", "commit", "-qm", "fixture"], check=True)
        clean, after = self.root / "clean", self.root / "after"
        first = package(source, clean)
        with (source / SCRIPTS[-1]).open("ab") as stream:
            stream.write(b"\n// dirty-only marker\n")
        self.assertTrue(subprocess.check_output(["git", "-C", source, "status", "--porcelain"]))
        self.assertEqual(first, package(source, after))
        self.assertEqual((clean / OUTPUT).read_bytes(), (after / OUTPUT).read_bytes())
        self.assertNotIn(b"dirty-only marker", (after / OUTPUT).read_bytes())
