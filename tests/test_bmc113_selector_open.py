"""Separate passive open-diode branch alternative from previous functional refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_selector_open import ROOT,reference
class BMC113SelectorOpenTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-selector-open-1024.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e0ea21ea822108345b68a70aa91fed1d263aeab510a245662d3645b6744fb658")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["open_error_direction_cases"],r["prior_functional_refusals_retained"]),(12,12,12,12))
        for q in r["rows"]:
            w=reference(q["selector"],q["load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["open_both_actual_v"],w)),r["limit_v"])
            self.assertLess(q["prior_required_forward_current_a"],0)
        self.assertGreater(max(q["deviation_from_ideal_unloaded_selector_v"]for q in r["rows"]),3.9)
        self.assertFalse(r["actual_amp_saturated_voltage_and_diode_leakage_qualified"])
