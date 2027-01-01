"""Translated candidate control headroom refusals remain visible."""
import json
from unittest import TestCase
from scripts.check_bmc070_tl074_controls import ROOT,TL074_SHA
class BMC070TL074ControlTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-tl074-controls-1126.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["ideal_matches"],r["ideal_refusals"],r["class_changes"]),(90,86,4,0))
        for q in r["rows"]:
            err=max(abs(a-b)for a,b in zip(q["candidate_v"],q["ideal_v"]))
            self.assertAlmostEqual(err,q["max_error_to_ideal_v"])
            self.assertEqual(err<=r["limit_v"],q["ideal_match"])
        self.assertGreater(max(q["max_error_to_ideal_v"]for q in r["rows"]),2.9)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_fitted_TL074_and_control_taper_shared_package_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
