import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_ideal_signal import CASES,FREQS,PROBES,LIMIT,deck
ROOT=Path(__file__).resolve().parents[1]
class Filter2IdealTests(TestCase):
    def test_actual_192_cases_and_mutation_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-ideal-signal-357.json").read_text())
        self.assertEqual(len(r["rows"]),192);self.assertEqual(tuple(r["frequencies_hz"]),FREQS);self.assertEqual(tuple(r["probe_nodes"]),PROBES)
        self.assertEqual({tuple(v[k] for k in ("channel","mode","frequency_resistance_fraction","Q_resistance_fraction","gain_resistance_fraction","source_ohm","load_ohm")) for v in r["rows"]},set(CASES))
        self.assertTrue(all(v["pass"] and v["max_complex_error_v"]<=LIMIT for v in r["rows"]))
        self.assertEqual(len(r["negative_controls"]),3);self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertIn("1meg",deck("hp",.2,.2,.25,0,10000));self.assertFalse(r["actual_pot_taper_qualified"])
        self.assertFalse(r["actual_switch_bridge_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
