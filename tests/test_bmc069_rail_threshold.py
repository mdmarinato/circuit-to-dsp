"""Preserve rail-dependent thresholds and asymmetric receiver loading."""
import json
from unittest import TestCase
from scripts.check_bmc069_rail_threshold import ROOT,ref
class BMC069RailThresholdTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-rail-threshold-1113.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(432,432))
        for q in r["rows"]:
            s=q["driven_side"]
            w=ref(q["hz"],q["rail_loads_ohm"][s],q["threshold_receiver_ohm"][s])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(q["actual"],w)),r["limit"])
            self.assertLessEqual(q["opposite_abs"],r["limit"])
        self.assertFalse(r["actual_TL074_supply_current_bias_ground_capacitor_ESR_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
