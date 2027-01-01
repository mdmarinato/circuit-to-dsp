"""Original compression and stricter replay refusals remain visible."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_candidate_dc_isolation import ROOT,PRIOR,PRIOR_SHA

class BMC054CandidateDCIsolationTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-candidate-dc-isolation-922.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"05a2828967cac4d86fdbd0b142937ab9f4a817d3637adeb47391332f072f395e")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((r["original_numeric_refusals"],r["original_rail_refusals"],r["isolation_passes"]),(2,4,0))
        self.assertEqual(r["isolation_limit_v"],1e-6)
        self.assertTrue(all(q["original_mix_max_error_v"]>1.5 and q["original_channel_max_error_v"]<1e-4 and q["isolated_replay_error_v"]<6.2e-6 for q in r["rows"]))
        self.assertFalse(r["physical_output_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
