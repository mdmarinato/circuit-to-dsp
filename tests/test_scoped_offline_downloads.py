from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from scripts.build_scoped_reference_downloads import main,DATA,DOWNLOADS


class ScopedOfflineDownloadsTests(TestCase):
    def test_exact_generated_offline_assets_without_compiler(self):
        with patch("scripts.export_scoped_adder.native_executable",side_effect=AssertionError("Unexpected compile")):
            main(check=True)
        self.assertTrue(DATA.is_file())
        self.assertEqual(len(list(DOWNLOADS.iterdir())),6)
