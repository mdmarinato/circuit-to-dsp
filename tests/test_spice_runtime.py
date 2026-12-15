"""The service must never fetch native code while processing a request."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from circuit2dsp import spice_runtime as runtime


class RuntimeTests(TestCase):
    def setUp(self):
        location = self.enterContext(TemporaryDirectory())
        self.library = Path(location) / "lib" / "private.so"
        self.enterContext(patch.object(runtime, "LOCAL", self.library))
        self.enterContext(patch.object(runtime.sys, "prefix", location))
        self.open = self.enterContext(patch.object(runtime, "urlopen"))
        self.load = self.enterContext(patch.object(runtime.ctypes, "CDLL"))

    def test_system_first_without_download(self):
        runtime.prepare()
        self.load.assert_called_once_with("libngspice.so.0")
        self.open.assert_not_called()

    def test_no_implicit_install_or_loading_changed_library(self):
        self.load.side_effect = OSError("missing")
        with self.assertRaisesRegex(OSError, "missing"):
            runtime.load_spice()
        self.library.parent.mkdir()
        self.library.write_bytes(b"bad local library")
        with self.assertRaisesRegex(OSError, "verification"):
            runtime.prepare()
        self.open.assert_not_called()
        self.assertEqual(self.load.call_count, 2)

    def test_refuse_bad_archive_before_extraction(self):
        self.load.side_effect = OSError("missing")
        self.open.return_value = BytesIO(b"not the archive")
        with (
            patch.object(runtime.platform, "machine", return_value="x86_64"),
            patch.object(runtime.sys, "platform", "linux"),
            self.assertRaisesRegex(OSError, "archive failed"),
        ):
            runtime.prepare()
        self.assertFalse(self.library.exists())
        self.load.assert_called_once_with("libngspice.so.0")
