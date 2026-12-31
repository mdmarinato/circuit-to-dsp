import itertools
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_wavefolder_input import FRACTIONS,SOURCES,LOADS,FREQS,LIMIT,expected
ROOT=Path(__file__).resolve().parents[1]
class WavefolderInputTests(TestCase):
    def test_actual_isolated_input_divider_bench(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-input-349.json").read_text())
        self.assertEqual(len(r["rows"]),54)
        self.assertEqual({(v["channel"],v["fraction_from_ground"],v["source_ohm"],v["explicit_bench_wiper_load_ohm"]) for v in r["rows"]},set(itertools.product((1,2),FRACTIONS,SOURCES,LOADS)))
        self.assertTrue(all(v["pass"] and v["max_complex_error_v"]<=LIMIT for v in r["rows"]))
        for v in r["rows"]:
            self.assertAlmostEqual(v["measured_wiper_gain"],expected(v["fraction_from_ground"],v["source_ohm"],v["explicit_bench_wiper_load_ohm"])[1],places=13)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["opamp_input_load_qualified"]);self.assertFalse(r["pot_taper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
