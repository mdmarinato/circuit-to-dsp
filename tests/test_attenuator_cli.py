"""Check the local attenuator export and exact source evidence."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from circuit2vult.automatic import convert
from test_kicad_attenuator import data

CLI = Path(__file__).resolve().parents[1] / "circuit2vult/circuit2vult.py"


class AttenuatorCliTest(unittest.TestCase):
    def test_xml_matches_an_independent_reference(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "authored.xml"
            source.write_bytes(data())
            reference = root / "independent.cir"
            reference.write_text("R4 mid in 10k\nR6 out mid 20k\nR9 0 mid 2.2k\nRload out 0 100k\n")
            out = root / "out"
            result = subprocess.run([sys.executable, CLI, source, "--attenuator-input", "J7",
                                     "--output-load-ohms", "100000", "--reference", reference,
                                     "--out", out], capture_output=True, text=True, timeout=45)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            report = json.loads((out / "report.json").read_text())
            model = report["attenuator_model"]
            digest = sha256(source.read_bytes()).hexdigest()
            self.assertEqual(report["reference"]["status"], "matched")
            self.assertEqual(model["source_sha256"], digest)
            self.assertEqual(model["original_input_sha256"], digest)
            self.assertEqual(model["output_jack"], "J3")
            self.assertEqual(len(report["native_attenuator"]["contacts"]), 12)
            self.assertAlmostEqual(model["gain_db"], -16.591922572, places=8)
            self.assertEqual(model["vult_sha256"], sha256((out / "Circuit.vult").read_bytes()).hexdigest())
            self.assertEqual(model["netlist_sha256"], sha256((out / "circuit.cir").read_bytes()).hexdigest())
            self.assertEqual(set(p.name for p in out.iterdir()), {"Circuit.vult", "circuit.cir", "report.json"})

    def test_schematic_export_uses_one_snapshot_and_separate_digests(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            schematic = root / "sourced.kicad_sch"
            original = b"(kicad_sch (version 20250114))"
            schematic.write_bytes(original)
            native = data()

            def export(snapshot):
                self.assertEqual(snapshot, original)
                schematic.write_bytes(b"changed after the read")
                return native

            with patch("circuit2vult.automatic.export_xml", side_effect=export):
                report = convert(schematic, root / "out", attenuator_input="J3", output_load_ohms=1000000)
            self.assertEqual(report["input_sha256"], sha256(original).hexdigest())
            self.assertEqual(report["attenuator_model"]["original_input_sha256"], sha256(original).hexdigest())
            self.assertEqual(report["native_attenuator"]["source_sha256"], sha256(native).hexdigest())
            self.assertEqual(report["attenuator_model"]["source_sha256"], sha256(native).hexdigest())

    def test_invalid_conditions_do_not_create_output(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "authored.xml"
            source.write_bytes(data())
            out = root / "out"
            for opts in ({"attenuator_input": "J7"}, {"output_load_ohms": 100000},
                         {"attenuator_input": "J99", "output_load_ohms": 100000},
                         {"attenuator_input": "J7", "output_load_ohms": 999},
                         {"attenuator_input": "J7", "output_load_ohms": 100000, "wdf": True}):
                with self.subTest(opts=opts), self.assertRaises(ValueError):
                    convert(source, out, **opts)
                self.assertFalse(out.exists())
            not_native = root / "test.cir"
            not_native.write_text("R1 in out 10k")
            with self.assertRaisesRegex(ValueError, "native KiCad"):
                convert(not_native, out, attenuator_input="J7", output_load_ohms=100000)
            self.assertFalse(out.exists())
