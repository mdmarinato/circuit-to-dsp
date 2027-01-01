"""Keep ideal decisions and explicit numerical-tie refusals separate."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_ideal_decisions import ROOT
class BMC059DecisionTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-ideal-decisions-955.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f279e9bfdc6a79c24789fd1cdf4f97339bdfd55b89f058cf9836af6f08f1626e")
        r=json.loads(raw)
        self.assertEqual((r["passes"],r["tie_refusals"],len(r["rows"])),(60,30,90))
        for q in r["rows"]:
            if q["status"]=="refused_numerical_tie":
                self.assertTrue(q["near_tie_contacts"]);self.assertIsNone(q["bits"]);self.assertIsNone(q["actual_v"])
            else:
                self.assertTrue(q["pass"]);self.assertEqual(q["bits"],[int(q["input_v"]>v)for v in q["thresholds_v"]])
        self.assertTrue(r["guard_not_physical_comparator_offset_or_hysteresis"])
        self.assertFalse(r["actual_comparator_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
