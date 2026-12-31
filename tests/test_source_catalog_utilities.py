"""Independent source-derived ideal-stage checks, not physical module certification."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import numpy as np

from circuit2dsp.circuit_catalog import load_record, studio_records
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
# Independent reference: explicitly retain both offset-pot half resistors and
# both supply-feed resistors (AC grounded ideal rails), rather than reusing the
# 148.5 kΩ Thevenin equivalent in the catalog. Both outputs have the stated load.
AFFINE = """
R10 in 0 100000
R11 in minus 47000
R12 0 upper 47000
R13 upper wiper 50000
R14 0 lower 47000
R15 lower wiper 50000
R16 wiper minus 100000
R17 first minus 100000
O10 first minus 0
R18 first secondminus 100000
R19 second secondminus 100000
O11 second secondminus 0
"""
# Independent mixer reference preserves the four open jacks individually
# rather than the parallel 50 kΩ reduction in the Studio record.
MIX = """
R10 in 0 100000
R11 in minus 100000
R12 unused2 0 100000
R13 unused2 minus 100000
R14 unused3 0 100000
R15 unused3 minus 100000
R16 unused4 0 100000
R17 unused4 minus 100000
R18 unused5 0 100000
R19 unused5 minus 100000
R20 first minus 100000
O10 first minus 0
R21 first secondminus 100000
R22 second secondminus 100000
O11 second secondminus 0
"""
CASES = {
    "bmc067-inverter": (
        ".netlist\nR10 in minus 100000\nR11 minus amp 100000\nO10 amp minus 0\nR12 amp out 1000\nR13 out 0 100000\n.end",
        -100 / 101, "RIN in sum 100k", "RIN in sum 200k"),
    "bmc068-negative": (
        ".netlist\n" + MIX.strip() +
        "\nR23 first out 1000\nR24 out 0 100000\nR25 second idleout 1000\nR26 idleout 0 100000\n.end",
        -100 / 101, "RIN in sum 100k", "RIN in sum 200k"),
    "bmc068-positive": (
        ".netlist\n" + MIX.strip() +
        "\nR23 second out 1000\nR24 out 0 100000\nR25 first idleout 1000\nR26 idleout 0 100000\n.end",
        100 / 101, "RIN in sum 100k", "RIN in sum 200k"),
    "bmc037-follower": (
        ".netlist\nO10 raw raw in\nR10 raw out 1000\nR11 out 0 100000\n.end",
        100 / 101, "R1 buf out 1k", "R1 buf out 2k"),
    "bmc074-negative": (
        ".netlist\n" + AFFINE.strip() +
        "\nR20 first out 1000\nR21 out 0 100000\nR22 second unused 1000\nR23 unused 0 100000\n.end",
        -100 / 47 * 100 / 101, "RIN in sum 47k", "RIN in sum 100k"),
    "bmc074-positive": (
        ".netlist\n" + AFFINE.strip() +
        "\nR20 second out 1000\nR21 out 0 100000\nR22 first unused 1000\nR23 unused 0 100000\n.end",
        100 / 47 * 100 / 101, "RIN in sum 47k", "RIN in sum 100k"),
}


class SourceCatalogUtilities(TestCase):
    def test_scoped_records_have_pinned_registered_source_and_pending_hardware(self):
        registry = json.loads((ROOT / "database/schematic-test-cases.json").read_text())
        cases = {case["id"]: case for case in registry["cases"]}
        listed = {item["id"]: item for item in studio_records()}
        for key in CASES:
            with self.subTest(key=key):
                record = load_record(key)
                case = cases[record["source_case"]]
                asset = next(a for a in case["assets"] if a["url"] == record["source_asset"])
                self.assertEqual(asset["sha256"], record["source_revision"]["sha256"])
                self.assertEqual(record["source_id"], case["source_id"])
                self.assertEqual(listed[key]["status"], "reference")
                self.assertIn("hardware unmeasured", listed[key]["scope_note"])
                self.assertEqual(record["validation"]["paired_physical_audio"]["status"], "pending")
                self.assertEqual(record["validation"]["automatic_topology"]["status"], "pending")

    def test_independent_spice_and_signed_compiled_values_detect_wrong_resistance(self):
        ref = ac_responses({key: row[0] for key, row in CASES.items()}, [20, 1000, 20000])
        # Bipolar values, zero and an abrupt sign reversal; within an ideal
        # linear model, no saturation or physical response is claimed.
        stimulus = np.array([0, 0.125, -0.25, 0.4, -0.4, 0., -0.125, 0.25])
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            for key, (_, target, old, new) in CASES.items():
                with self.subTest(key=key):
                    netlist = load_record(key)["studio"]["netlist"]
                    self.assertEqual(netlist.count(old), 1)
                    path = work / (key + ".cir")
                    path.write_text(netlist + "\n")
                    out = work / key
                    report = convert(path, out)
                    self.assertEqual(report["status"], "passed")
                    self.assertEqual(report["hardware"], "not_run")
                    self.assertEqual(report["input_sha256"], sha256(path.read_bytes()).hexdigest())
                    self.assertLess(max(abs(z - target) for z in ref[key]), 1e-7)
                    source = (out / "Circuit.vult").read_text()
                    got, kernel = render_filter(source, stimulus)
                    self.assertEqual(kernel, report["measurement"]["kernel_sha256"])
                    self.assertLess(float(np.max(np.abs(got - target * stimulus))), 1e-8)
                    self.assertLess(float(np.max(np.abs(got - ref[key][1].real * stimulus))), 1e-7)
                    # The independent oracle must reject a deliberately changed
                    # resistor even if the altered circuit validates against itself.
                    path.write_text(netlist.replace(old, new) + "\n")
                    bad = work / (key + "-mutant")
                    self.assertEqual(convert(path, bad)["status"], "passed")
                    changed, _ = render_filter((bad / "Circuit.vult").read_text(), stimulus)
                    self.assertGreater(float(np.max(np.abs(changed - target * stimulus))), 1e-3)
