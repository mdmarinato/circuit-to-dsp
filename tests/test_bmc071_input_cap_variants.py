"""Both original ceramic values change simultaneous-input risk."""
import json
from unittest import TestCase
from scripts.check_bmc071_input_cap_variants import ROOT
class BMC071InputCapVariantTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-input-cap-variants-1131.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(24,24,2048))
        self.assertEqual(r["overlap_samples_by_cap"],{"1e-08":1924,"1e-07":6912})
        for q in r["rows"]:
            self.assertLessEqual(q["max_error_v"],r["limit_v"])
            self.assertLessEqual(q["simultaneous_set_reset_threshold_samples"][0],min(q["above_threshold_samples"][:2]))
            self.assertLessEqual(q["simultaneous_set_reset_threshold_samples"][1],min(q["above_threshold_samples"][2:]))
        self.assertFalse(r["actual_fitted_population_NOR_metastability_and_comparator_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
