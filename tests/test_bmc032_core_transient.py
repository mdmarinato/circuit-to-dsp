"""BMC032 independent FOH conditional core and preserved scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_core_transient import ROOT,reference,stimulus,LIMIT,FRAMES

class BMC032CoreTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-core-transient-865.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"124109d52785ffb4068383c4e6f72f74fad96243579501580fbb5de586f738f8")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(18,18,8192))
        self.assertLessEqual(max(q["max_error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_gang_mutation_error_v"],.13)
        self.assertFalse(r["actual_part_dynamics_and_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_shape_and_initial_state(self):
        x=reference((.25,.9),.5,stimulus("pulse"))
        self.assertEqual(x.shape,(FRAMES,4))
        self.assertTrue((x[0]==0).all())
