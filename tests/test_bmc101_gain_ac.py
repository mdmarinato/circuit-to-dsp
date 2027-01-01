"""First gain AC keeps numeric failures and rejects missing DC return."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_gain_ac import ROOT,deck

class BMC101GainAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-gain-ac-892.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ec7423685ff450c7b1678e74453eb0e350c9e738ccf0e560b3d3b7e582edd721")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(135,94))
        self.assertEqual(sum(not q["pass"]for q in r["rows"]),41)
        self.assertEqual(r["limit_v_per_v"],1e-7)
        self.assertTrue(r["missing_100k_DC_return_refused"])
        with self.assertRaises(ValueError):deck(.5,33000,True)
        self.assertFalse(r["actual_TL074_headroom_or_full_path_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
