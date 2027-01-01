"""Keep both candidate state divergences and censored active gates explicit."""
import json
from unittest import TestCase
from scripts.check_bmc070_tl074_timing import ROOT,TL074_SHA
class BMC070TL074TimingTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-tl074-timing-1127.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["exact_ideal_sign_matches"],r["exact_ideal_sign_refusals"],r["candidate_censored_active_cases"]),(12,9,3,6))
        self.assertEqual(sum(q["sign_state_mismatch_samples"]for q in r["rows"]),3)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_diode_current_limit_shared_package_gate_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
