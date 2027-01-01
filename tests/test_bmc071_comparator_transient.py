"""Keep transient sign mismatches and untabulated logic values explicit."""
import json
from unittest import TestCase
from scripts.check_bmc071_comparator_transient import ROOT,TL074_SHA
class BMC071ComparatorTransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-comparator-transient-1137.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["raw_sign_mismatches"],r["table_ambiguous_samples"],r["table_classified_mismatches"],r["untabulated_12v_observations"]),(12,96,32,24,32768))
        for q in r["rows"]:
            if q["forced_supply_rail_v"]==12:
                self.assertIsNone(q["candidate_table_classified_samples"])
                self.assertIsNone(q["candidate_table_classified_mismatches"])
            else:self.assertEqual(q["candidate_table_classified_samples"]+q["candidate_table_ambiguous_samples"],r["frames_per_case"]*4)
        self.assertFalse(r["actual_comparator_overload_recovery_NOR_dynamics_and_cap_population_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
