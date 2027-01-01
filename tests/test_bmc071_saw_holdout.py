"""The slower saw holdout separates the two original input populations."""
import json
from unittest import TestCase
from scripts.check_bmc071_saw_holdout import ROOT
class BMC071SawHoldoutTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-saw-holdout-1139.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(6,6))
        rows={(q["source_cap_f"],q["rise_duration_s"]):q for q in r["rows"]}
        for c in (1e-8,1e-7):
            self.assertIsNotNone(rows[c,.01]["first_above_threshold_sample_s"])
            self.assertIsNone(rows[c,.5]["first_above_threshold_sample_s"])
        self.assertIsNone(rows[1e-8,.1]["first_above_threshold_sample_s"])
        self.assertAlmostEqual(rows[1e-8,.1]["actual_ramp_peak_v"],.05)
        self.assertAlmostEqual(rows[1e-7,.1]["ideal_crossing_s"],.0027131509498757563)
        self.assertFalse(r["actual_fitted_capacitor_comparator_delay_NOR_state_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
