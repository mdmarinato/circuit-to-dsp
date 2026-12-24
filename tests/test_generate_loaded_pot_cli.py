"""Exercise the local Studio netlist generator as a real command."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from circuit2dsp.converter import analyze_netlist

ROOT = Path(__file__).resolve().parents[1]
COMMAND = ROOT / "scripts/generate_loaded_pot.py"
FIXTURE = ROOT / "fixtures/factory/loaded-pot-quarter.cir"


class GenerateLoadedPotCLI(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "take.cir"

    def run_cli(self, position="25", source="1000", track="100000", load="33000", output=None):
        return subprocess.run([sys.executable, str(COMMAND), "--position-percent", position,
                               "--source-ohms", source, "--track-ohms", track,
                               "--load-ohms", load, "--out", str(output or self.output)],
                              capture_output=True, text=True, check=False)

    def test_quarter_matches_original_and_records_parameters(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = self.output.read_bytes()
        self.assertIn(b"position_percent=25 source_ohms=1000 track_ohms=100000 load_ohms=33000", data)
        self.assertEqual(analyze_netlist(data)["source"], analyze_netlist(FIXTURE.read_bytes())["source"])

    def test_true_top_merges_nodes_and_preserves_load(self):
        result = self.run_cli(position="100")
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = self.output.read_bytes()
        self.assertIn(b"R1 in out 1000\nR2 out 0 100000\nR3 out 0 33000\n", raw)
        self.assertEqual(set(analyze_netlist(raw)["graph"]["nodes"]), {"in", "out", "0"})

    def test_fractional_values_are_exact_and_studio_readable(self):
        result = self.run_cli(position="12.5", track="575.125", load="2400.75")
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = self.output.read_bytes()
        self.assertIn(b"R2 top out 503.234375\nR3 out 0 71.890625\nR4 out 0 2400.75\n", raw)
        self.assertIn("fun filter_sample", analyze_netlist(raw)["source"])

    def test_rejects_grounded_or_unqualified_segments_without_artifact(self):
        for position, text in (("0", "wiper is ground"), ("0.000001", "at least 1 ohm"),
                               ("99.999999", "at least 1 ohm"), ("100.000001", "between 0 and 100")):
            with self.subTest(position=position):
                result = self.run_cli(position=position)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(text, result.stderr)
                self.assertFalse(self.output.exists())

    def test_rejects_infinite_negative_and_out_of_range_parameters(self):
        for value in ("nan", "inf", "0", "-1", "1e3", "10000001", "0.999999"):
            with self.subTest(value=value):
                self.assertNotEqual(self.run_cli(load=value).returncode, 0)
                self.assertFalse(self.output.exists())

    def test_does_not_truncate_existing_file_or_follow_symlink(self):
        self.output.write_text("existing")
        self.assertNotEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.output.read_text(), "existing")
        dangling = self.root / "dangling.cir"
        target = self.root / "untouched.cir"
        dangling.symlink_to(target)
        self.assertNotEqual(self.run_cli(output=dangling).returncode, 0)
        self.assertTrue(dangling.is_symlink())
        self.assertFalse(target.exists())
