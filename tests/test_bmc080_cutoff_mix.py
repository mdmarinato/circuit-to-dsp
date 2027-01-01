"""Compare loaded source pot boundaries without qualifying transistor current."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc080_cutoff_mix import ROOT,PRIOR,FRACTIONS,CVS,CURRENTS,reference


class BMC080CutoffMixTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-cutoff-mix-759.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"32aa9b8483318223b3a13e6f71654e88686256aa60cc6870d8d91f9507675e57")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(FRACTIONS)*len(CVS)*len(CURRENTS))
        self.assertEqual(r["passes"],90)
        for row in r["rows"]:
            expected=reference(row["electrical_fractions"],row["imposed_cv_v"],row["imposed_base_injection_a"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],expected)),r["limit_v"])
        self.assertGreater(r["wrong_CCV_resistor_error_v"],.3)
        self.assertFalse(r["actual_BJT_base_current_and_ladder_bias_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
