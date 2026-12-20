"""The optional reader can supply review evidence without changing graph verification."""

from types import SimpleNamespace
from unittest import TestCase, skipUnless
import shutil

from scripts.compare_readers import FIXTURES, compare


class ReaderStudyTests(TestCase):
    def setUp(self):
        pins = [SimpleNamespace(number="", net=name) for name in ("N1", "N2")]
        self.reader = SimpleNamespace(parts=[
            SimpleNamespace(refdes="C1", kind="capacitor", value="100n", pins=pins),
            SimpleNamespace(refdes="R1", kind="resistor", value="10k", pins=pins),
        ], nets=[], warnings=[])

    @skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_equal_inventory_does_not_verify_wiring(self):
        row = compare(FIXTURES / "high_pass_mono_no_popups.pdf", self.reader)
        self.assertEqual(row["circuit2dsp"]["status"], "matched")
        candidate = row["schematic_netlist"]
        self.assertTrue(candidate["inventory_match"])
        self.assertEqual(candidate["missing_ports"], ["0", "in", "out"])
        self.assertEqual(candidate["pin_graph"], "unverified")

    def test_second_reader_cannot_rescue_an_open_pin(self):
        row = compare(FIXTURES / "high_pass_open.pdf", self.reader)
        self.assertTrue(row["control"])
        self.assertEqual(row["circuit2dsp"]["status"], "rejected")
        self.assertIsNone(row["schematic_netlist"]["inventory_match"])
