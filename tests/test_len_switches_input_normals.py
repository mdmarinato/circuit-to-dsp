import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_input_normals import MASKS,RS,FREQS,LIMIT,target
ROOT=Path(__file__).resolve().parents[1]
class SwitchesInputNormalsTests(TestCase):
    def test_exact_all_masks_and_wrong_normal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-input-normals-377.json").read_text())
        self.assertEqual(r["frequencies_hz"],list(FREQS))
        self.assertEqual(r["limit_v"],LIMIT)
        self.assertEqual({(tuple(v["jack_patched"]),v["driver"],v["source_ohm"]) for v in r["rows"]},
                         {(m,d,s) for m in MASKS for d in range(1,5) for s in RS})
        self.assertEqual(len(r["rows"]),128)
        self.assertTrue(all(v["pass"] and v["max_complex_error_v"]<=LIMIT for v in r["rows"]))
        self.assertTrue(r["negative_control"]["refused"])
        self.assertFalse(r["actual_jack_switch_qualified"]);self.assertFalse(r["actual_buffer_load_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual(target((True,False,True,False),0,1000),[50000/51000,50000/51000,0,0])
        self.assertEqual(target((False,False,False,False),0,1000),[0,0,0,0])
