"""Keep independent reference failures visible at their original threshold."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_spreader_holdout import ROOT,DRIVES,LIMIT,JS_LIMIT,FLOAT_LIMIT

class IdealSpreaderHoldoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-spreader-holdout-794.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bd4641ec3862954b798311aff5139a7afe0b9cdc627b1b2f9258bbc031651d21")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["all_passes"],r["simulator_passes"],r["js_passes"],r["native_passes"]),(128,124,124,124,128))
        self.assertEqual(r["unique_scalar_comparisons_per_host"],512)
        self.assertEqual({tuple(x["forced_main_cv_v"])for x in r["rows"]},set(DRIVES))
        for row in r["rows"]:
            self.assertEqual(row["simulator_pass"],row["ngspice_oracle_error_v"]<=LIMIT)
            self.assertEqual(row["js_pass"],row["js_ngspice_error_v"]<=JS_LIMIT)
            self.assertEqual(row["native_pass"],row["native_ngspice_error_v"]<=FLOAT_LIMIT)
            self.assertEqual(row["all_pass"],row["simulator_pass"]and row["js_pass"]and row["native_pass"])
            self.assertNotIn(row["profile_index"],r["refused_profile_indices"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
