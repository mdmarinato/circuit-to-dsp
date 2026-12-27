from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.study_external_altium_vco import INPUTS, study


class ExternalAltiumVcoStudyTests(TestCase):
    def test_same_size_substitute_is_refused_before_intake(self):
        name, (length, _) = next(iter(INPUTS.items()))
        with TemporaryDirectory() as d, patch(
            "scripts.study_external_altium_vco.HTTPServer", side_effect=AssertionError("No intake")
        ):
            directory = Path(d)
            (directory / name).write_bytes(b"%PDF-" + b"0" * (length - 5))
            with self.assertRaisesRegex(ValueError, "pinned revision"):
                study(directory)
