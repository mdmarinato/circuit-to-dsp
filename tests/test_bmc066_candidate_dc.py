"""DC candidate retains numeric and necessary rail refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_candidate_dc import ROOT,TL072_SHA

class BMC066CandidateDcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-candidate-dc-884.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"eb9ce629ec4b0d5051e1fd68e50a00f18e61e1b1282e67a06e2e4855695a27e9")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL072_SHA)
        self.assertEqual((r["tested"],r["passes"],r["rail_refusals"]),(58,48,6))
        self.assertEqual(sum(not q["pass_all"]for q in r["rows"]if "pass_all"in q),10)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_TL072_input_common_mode_headroom_or_board_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
