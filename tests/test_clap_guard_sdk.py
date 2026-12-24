"""Check the guarded builder's tracked vendor input boundary."""

import subprocess

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build_plugin import require_clean_guarded_dpf


class GuardedSdkTests(unittest.TestCase):
    def test_guarded_sdk_rejects_tracked_edits(self):
        with TemporaryDirectory() as folder:
            self.check_tracked_edits(Path(folder))

    def check_tracked_edits(self, tmp_path):
        def git(*args):
            subprocess.run(["git", "-C", tmp_path, *args], check=True, capture_output=True)

        git("init")
        source = tmp_path / "vendor.hpp"
        source.write_text("original\n")
        git("add", "vendor.hpp")
        git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "fixture")
        (tmp_path / "untracked.txt").write_text("not covered by tracked-file check\n")
        require_clean_guarded_dpf(tmp_path)

        source.write_text("edited\n")
        with self.assertRaisesRegex(ValueError, "clean tracked files"):
            require_clean_guarded_dpf(tmp_path)
        git("add", "vendor.hpp")
        # Even if the working file matches HEAD again, the staged edit must fail.
        source.write_text("original\n")
        with self.assertRaisesRegex(ValueError, "clean tracked files"):
            require_clean_guarded_dpf(tmp_path)
