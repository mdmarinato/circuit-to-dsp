"""Candidate transient refusals cannot be replaced by ideal trigger signs."""
import json
from unittest import TestCase
from scripts.check_bmc069_tl074_transient import ROOT,TL074_SHA
class BMC069TL074TransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-tl074-transient-1117.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["exact_ideal_matches"],r["exact_ideal_refusals"]),(8,0,8))
        self.assertEqual(sum(sum(q["sample_state_mismatches"])for q in r["rows"]),106)
        for q in r["rows"]:
            self.assertFalse(q["exact_ideal_state_match"])
            for a,b,m in zip(q["ideal_sign_sample_counts"],q["candidate_terminal_above_imposed_2_5v_counts"],q["sample_state_mismatches"]):
                self.assertGreaterEqual(m,abs(a-b))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_comparator_overload_recovery_and_shared_package_physical_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
