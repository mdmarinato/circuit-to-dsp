"""Exact ideal stability classes must not be silently damped."""
from pathlib import Path
import json
from hashlib import sha256
from fractions import Fraction as F
from unittest import TestCase
from scripts.check_bmc106_ideal_stability import measure,classify,polynomial
ROOT=Path(__file__).resolve().parents[1]
class BMC106IdealStabilityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-ideal-stability-982.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"855cc526694fd5cf48e848f910ffbfd398e8bcc228dcb98d25cee7e816a900df")
        r=json.loads(raw)
        self.assertEqual(r["counts"],{"stable":94,"marginal":5,"unstable":26})
        self.assertEqual(json.loads(json.dumps(measure())),r)
        self.assertEqual(classify(*polynomial(F(1),F(1),F(1))),"marginal")
        self.assertEqual(classify(*polynomial(F(1),F(0),F(1))),"unstable")
        self.assertEqual(classify(*polynomial(F(1),F(0),F(1),True)),"stable")
        for q in r["rows"]:
            self.assertEqual(q["stable_DSP_profile_allowed"],q["conditional_class"]=="stable")
            self.assertEqual(q["conditional_class"],classify(*(F(q[k])for k in ("coefficient_s2","coefficient_s","coefficient_constant"))))
        self.assertFalse(r["actual_gang_tracking_and_physical_oscillation_qualified"])
