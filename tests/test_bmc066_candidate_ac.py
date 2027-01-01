"""Translated TI candidate and original qualification boundaries."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_candidate_ac import ROOT,TL072_SHA

class BMC066CandidateAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-candidate-ac-883.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f6af1d2535d32b1c595d74d0afa08de4ce0cd0e4556cd577df27fd3263766890")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL072_SHA)
        self.assertEqual((r["passes"],len(r["rows"]),r["observation_passes"]),(336,336,3360))
        self.assertEqual((r["null_passes"],r["null_observations"]),(1960,1960))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertTrue(r["12V_extrapolation_diagnostic"])
        self.assertFalse(r["actual_fitted_part_supply_and_board_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
