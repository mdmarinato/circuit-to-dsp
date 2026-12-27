import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.kicad_leveler import export_pair, qualify
from circuit2vult.memory_factory import compile_leveler, emit_leveler_c


ROOT = Path(__file__).resolve().parents[1]
KICAD = ROOT / "fixtures/kicad"
SCHEMATIC = KICAD / "two_reservoir_leveler.kicad_sch"
FIXTURE = (ROOT / "fixtures/factory/two-reservoir-leveler.cir").read_bytes()
DIRECTIVE = (b'(text ".tran 1u 10m" (at 65 99 0) '
             b'(effects (font (size 1.27 1.27))) (uuid "7700f9a0-4594-448d-adb9-fa42ae9828d5"))')


@unittest.skipUnless(shutil.which("kicad-cli"), "KiCad 10 required")
class KiCadLevelerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp:
            cls.xml, cls.spice = export_pair(SCHEMATIC.read_bytes(), Path(tmp))

    def test_export_and_fixture_c_agree(self):
        model, evidence = qualify(self.xml, self.spice)
        self.assertCountEqual(self.spice.splitlines(),
                              (KICAD / "two_reservoir_leveler-export.cir").read_bytes().splitlines())
        self.assertEqual(emit_leveler_c(model), emit_leveler_c(compile_leveler(FIXTURE)))
        self.assertEqual(evidence["pin_contacts"], 17)
        self.assertEqual(evidence["ports"], {
            "in": {"role": "input", "reference": "TP1", "pin": "1"},
            "out": {"role": "output", "reference": "TP2", "pin": "1"},
            "0": {"role": "return", "reference": "TP3", "pin": "1"},
        })

    def test_supported_rc_variant_export(self):
        variant = SCHEMATIC.read_bytes().replace(b'"Value" "35k"', b'"Value" "70k"')
        self.assertNotEqual(variant, SCHEMATIC.read_bytes())
        with TemporaryDirectory() as tmp:
            xml, spice = export_pair(variant, Path(tmp))
        model, _ = qualify(xml, spice)
        self.assertAlmostEqual(model.fast_seconds, .070)

    def test_pin_or_model_mismatch_rejected(self):
        samples = [
            (self.xml.replace(b'ref="B1" pin="2"', b'ref="B1" pin="1"'), self.spice),
            (self.xml.replace(b'<node ref="TP1" pin="1"', b'<node ref="TP2" pin="1"'), self.spice),
            (self.xml.replace(b'1=+ 2=-', b'1=- 2=+'), self.spice),
            (self.xml, self.spice.replace(b"R2 rect fast", b"R2 rect slow")),
            (self.xml, self.spice.replace(b"v=abs(v(in))", b"v=abs(v(out))")),
        ]
        for xml, spice in samples:
            with self.subTest(xml_changed=xml != self.xml, spice_changed=spice != self.spice):
                self.assertNotEqual((xml, spice), (self.xml, self.spice))
                with self.assertRaises(ValueError):
                    qualify(xml, spice)

    def test_matching_but_unsupported_behavior_rejected(self):
        old, new = b"exp(-1.8*v(fast)-0.85*v(slow))", b"exp(-1.8*v(fast)+0.85*v(slow))"
        with self.assertRaisesRegex(ValueError, "must match"):
            qualify(self.xml.replace(old, new), self.spice.replace(old, new))

    def test_actual_kicad_directive_never_yields_c(self):
        fixture = SCHEMATIC.read_bytes().rstrip()
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            bad, output = work / "invalid.kicad_sch", work / "result"
            bad.write_bytes(fixture[:-1] + DIRECTIVE + b"\n)\n")
            raw = work / "spice"
            raw.mkdir()
            _, spice = export_pair(bad.read_bytes(), raw)
            self.assertIn(b".tran 1u 10m", spice)
            result = subprocess.run([sys.executable, "-m", "circuit2vult.kicad_leveler",
                                     bad, output], cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"directives", result.stderr)
            self.assertFalse(output.exists())

    def test_cli_records_exact_inputs_and_c(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            subprocess.run([sys.executable, "-m", "circuit2vult.kicad_leveler",
                            SCHEMATIC, out], cwd=ROOT, check=True)
            record = json.loads((out / "conversion.json").read_bytes())
            self.assertEqual(record["schematic_sha256"], hashlib.sha256(SCHEMATIC.read_bytes()).hexdigest())
            self.assertEqual(set(record["sha256"]), {"leveler.xml", "leveler.cir", "leveler.c"})
            for name, expected in record["sha256"].items():
                self.assertEqual(expected, hashlib.sha256((out / name).read_bytes()).hexdigest())
            self.assertEqual((out / "leveler.c").read_text(), emit_leveler_c(compile_leveler(FIXTURE)))


if __name__ == "__main__":
    unittest.main()
