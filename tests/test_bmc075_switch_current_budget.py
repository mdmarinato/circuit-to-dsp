"""Keep voltage bounds and continuous-current reference separate from transient qualification."""
import json
from hashlib import sha256
from collections import Counter
from unittest import TestCase
from scripts.check_bmc075_switch_current_budget import ROOT,PRIOR,reference


class BMC075SwitchCurrentBudgetTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-switch-current-budget-740.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d8ee63edb75855c041ad74088e8f73181219e6c5539a572d1babe0ae63b4d563")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["numeric_passes"],len(r["rows"]),r["within_continuous_reference"]),(120,120,92))
        self.assertEqual(Counter(x["role"]for x in r["rows"]if not x["within_candidate_continuous_current_reference"]),
                         {"reset":12,"transfer":16})
        for row in r["rows"]:
            want=reference(row["role"],row["hypothetical_ron_ohm"],row["forced_held_v"],row["forced_other_v"],row["hypothetical_smooth_ohm"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["numeric_limit"])
            self.assertEqual(row["within_candidate_continuous_current_reference"],abs(want[-1])<=.01)
        self.assertTrue(r["continuous_limit_is_not_pulse_rating"])
        self.assertFalse(r["actual_pulse_current_safety_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):reference("reset",125.,13.,0.)
