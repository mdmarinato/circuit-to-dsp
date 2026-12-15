from pathlib import Path
import tempfile
import unittest

from circuit2dsp.converter import ROOT, analyze


class VectorCircuitTests(unittest.TestCase):
    fixture = ROOT / "examples/vector_rc.pdf"

    def modified(self, old, new):
        # Same-length edits preserve the cross-reference offsets in the fixture.
        data = self.fixture.read_bytes()
        self.assertEqual(data.count(old), 1)
        self.assertEqual(len(old), len(new))
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "cell.pdf"
            pdf.write_bytes(data.replace(old, new))
            return analyze(pdf)

    def test_capacitance_changes_transfer_function(self):
        original = analyze(self.fixture)
        changed = self.modified(b"<3130306e>", b"<3230306e>")  # 100n -> 200n
        self.assertEqual(original["kind"], "low_pass")
        self.assertIn("159 Hz", original["evidence"][-1])
        self.assertIn("79.6 Hz", changed["evidence"][-1])
        self.assertNotEqual(original["source"], changed["source"])

    def test_gap_is_not_connected(self):
        with self.assertRaisesRegex(ValueError, "capacitor plates"):
            self.modified(b"190 98 l", b"190 99 l")
