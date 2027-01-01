"""Keep rail feasibility and numerical failures separate from physical headroom."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_four_outputs import ROOT,PRIOR,RAILS,FRACTIONS,DRIVES,LOAD_CASES,reference


class BMC041FourOutputTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-four-outputs-786.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6d349ede6755b009b09f5c7cb3c86f0b8a1c9635620c49b45608bb11cacfd5ff")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(RAILS)*len(FRACTIONS)*len(DRIVES)*len(LOAD_CASES))
        self.assertEqual((r["passes"],r["tested"],r["rail_refusals"]),(57,58,22))
        for row in r["rows"]:
            want,stages=reference(row["rail_v"],row["electrical_fractions"],row["forced_main_and_cv_v"],
                                  row["main_source_ohm"],row["receiver_loads_ohm"])
            if max(abs(x)for x in stages)>=row["rail_v"]:
                self.assertEqual(row["status"],"refused_ideal_above_or_at_supply")
                self.assertNotIn("actual",row)
            else:
                err=max(abs(a-b)for a,b in zip(row["actual"],want))
                self.assertEqual(row["pass_all"],err<=r["limit_v"])
        refused=[x for x in r["rows"]if x.get("pass_all")is False]
        self.assertEqual(len(refused),1)
        self.assertEqual(refused[0]["rail_v"],15)
        self.assertGreater(refused[0]["max_error_v"],r["limit_v"])
        self.assertGreater(r["wrong_minus2_feedback_error_v"],.88)
        self.assertFalse(r["actual_TL074_TL072_headroom_and_taper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
