"""Independent authored-pair Jacobian comparison at nine source nodes."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_generic_pair_ac import ROOT,reference
class BMC109GenericPairACTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-generic-pair-ac-1014.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e2d37953c790315e201434c84895f0f7e6a29deef37230899642d0b1a76a88ba")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        for q in r["rows"]:
            w=reference(*q["profile"],q["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(q["actual"],w)),r["limit_v_per_v"])
        self.assertFalse(r["actual_transistor_capacitances_and_TL074_bandwidth_qualified"])
