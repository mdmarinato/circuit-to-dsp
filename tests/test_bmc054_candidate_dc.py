"""Do not promote the candidate beyond the forced rails or numeric guard."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_candidate_dc import ROOT,TL074_SHA

class BMC054CandidateDCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-candidate-dc-921.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6785ed6f8229993da41a549d6541ae91209222a02b46e8b5b4bffc1ee843cfe3")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["tested"],r["passes"],r["rail_refusals"]),(100,96,94,4))
        self.assertEqual(r["limit_v"],.01)
        self.assertEqual(sum(q.get("numeric_pass")is False for q in r["rows"]),2)
        self.assertTrue(all(q["ideal_stage_peak_v"]>=q["forced_rail_v"] for q in r["rows"] if q["status"]=="necessary_rail_refusal"))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_package_headroom_board_or_headphone_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
