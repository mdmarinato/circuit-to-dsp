"""Sign agreement cannot qualify the unsupported imposed comparator levels."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_tl074_comparator_candidate import ROOT
class BMC059ComparatorCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-tl074-comparator-candidate-956.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f755ea55a4f8606ac4850b49b582828d66273c4e7b40db44a3b52e92ea402667")
        r=json.loads(raw)
        self.assertEqual((r["sign_matches"],r["prior_imposed_level_matches"],r["prior_imposed_level_refusals"],len(r["rows"])),(108,0,108,108))
        self.assertTrue(all(q["error_to_prior_imposed_v"]>r["prior_imposed_level_limit_v"]for q in r["rows"]))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertTrue(r["12V_extrapolation_diagnostic"])
        self.assertFalse(r["actual_comparator_overload_recovery_slew_and_shared_package_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
