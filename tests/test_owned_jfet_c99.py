"""Real C99 output against native ngspice at previously unchecked biases."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.check_owned_jfet_attenuator import DECK, ORACLE, residual

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/owned-jfet/shunt-dc.json"


def command(*args):
    return subprocess.run([sys.executable, "-m", "circuit2vult.owned_jfet_dc", *map(str, args)],
                          cwd=ROOT, capture_output=True, timeout=10)


class OwnedJFETC99Tests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "requires C99 compiler")
    def test_compiled_source_matches_native_jfet_on_an_offset_sweep(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            source, executable = root / "export.c", root / "probe"
            exported = command(FIXTURE, "--out", source)
            self.assertEqual(exported.returncode, 0, exported.stderr)
            subprocess.run(["cc", "-std=c99", "-pedantic", "-Wall", "-Wextra", "-Werror", "-O2",
                            str(source), "-lm", "-o", str(executable)], check=True, timeout=15)
            for gate in (-1.6, -0.8, -0.4):
                deck, data = root / "case.cir", root / "sweep.txt"
                deck.write_text(DECK.format(gate=gate))
                subprocess.run([sys.executable, "-c",
                                ORACLE.replace("dc vin -0.08 0.08 0.01", "dc vin -0.075 0.075 0.015"),
                                str(deck), str(data)], cwd=ROOT, check=True, timeout=10)
                rows = [list(map(float, line.split())) for line in data.read_text().splitlines()]
                self.assertEqual(len(rows), 11)
                for index, (_, vin, _, expected, _, _) in enumerate(rows):
                    self.assertAlmostEqual(vin, (index - 5) * .015, delta=1e-10)
                    if index % 2 == 0:  # ±.075, ±.045, ±.015: not in the original 10mV sweep.
                        obtained = float(subprocess.check_output([executable, str(vin), str(gate)], timeout=3))
                        self.assertAlmostEqual(obtained, expected, delta=2e-7)
                        self.assertLess(abs(residual(vin, obtained, gate)), 5e-10)
                data.unlink()
            for invalid in (("0.081", "-0.8"), ("nan", "-0.8"), ("0.02", "-0.81")):
                refused = subprocess.run([executable, *invalid], capture_output=True, timeout=3)
                self.assertEqual((refused.returncode, refused.stdout), (2, b""))

    def test_changed_declaration_never_creates_source(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for section, key, value in (("pins", "G", "out"), ("model", "vto_v", -1),
                                        ("source", "input_v", [-0.09, 0.08])):
                config = json.loads(FIXTURE.read_bytes())
                config[section][key] = value
                declared, output = root / "candidate.json", root / "refused.c"
                declared.write_text(json.dumps(config))
                refused = command(declared, "--out", output)
                self.assertEqual(refused.returncode, 2)
                self.assertFalse(output.exists())
