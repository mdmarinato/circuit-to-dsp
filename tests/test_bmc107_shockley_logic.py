"""Separate numeric agreement from logic failures at weak forced swing."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_shockley_logic import ROOT,reference
class BMC107ShockleyLogicTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-shockley-logic-994.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e73e36020935973c03ae914a05268951342daba208a6214d191d40b98050d7ef")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["numerical_passes"],r["logic_passes"]),(32,32,20))
        for q in r["rows"]:
            w=reference(q["rail_v"],*q["raw_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertEqual(sum(not q["logic_pass"]for q in r["rows"]),12)
        self.assertFalse(r["actual_1N4148_breakdown_capacitance_and_amplifier_swing_qualified"])
