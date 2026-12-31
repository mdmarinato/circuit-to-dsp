import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_joint_ideal import CASES,FREQS,OUTPUTS,LIMIT
ROOT=Path(__file__).resolve().parents[1]
class Filter2JointIdealTests(TestCase):
    def test_actual_all_masks_fixed_pairs_and_missing_normal_control(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-joint-ideal-359.json").read_text())
        self.assertEqual(len(r["rows"]),48);self.assertEqual(tuple(r["frequency_hz"]),FREQS);self.assertEqual(tuple(r["probe_nodes"]),OUTPUTS)
        self.assertEqual({(tuple(v["input_mask"]),v["driven_input"]-1,v["pair_index"],(v["source_ohm"],v["load_ohm"])) for v in r["rows"]},set(CASES))
        self.assertTrue(all(v["pass"] and v["max_complex_error_v"]<=LIMIT for v in r["rows"]))
        self.assertTrue(r["wrong_normal_control"]["refused"])
        self.assertFalse(r["actual_switch_bridge_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
