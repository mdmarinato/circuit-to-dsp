"""Preserve the low-load high-frequency translated candidate refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_left_headphone_candidate import ROOT,TL074_SHA
class BMC054LeftHeadphoneCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-left-headphone-candidate-916.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"80eb8995f2d27c25a17989a855076280408ff39c31e6818b594c1078e272d903")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"],r["observation_passes"]),(350,342,1050,1034))
        refused=[q for q in r["rows"]if not q["pass"]]
        self.assertEqual(len(refused),8)
        self.assertTrue(all(q["imposed_load_ohm"]==16 and q["frequency_hz"]==20000 and q["checks"][0]["pass"] for q in refused))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_large_signal_current_output_safety_or_right_headphone_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
