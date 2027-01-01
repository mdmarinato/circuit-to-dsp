"""Recover interior knots only; endpoint refusal remains explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc097_candidate_rectifier_adjacent import ROOT,PRIOR,IDEAL


class BMC097CandidateAdjacentTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-candidate-rectifier-adjacent-731.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b16822c551e92ca35700d53f99e4c5a99471304650b4bf046371282ed72035d5")
        r=json.loads(raw)
        self.assertEqual((r["prior_candidate_sha256"],r["prior_ideal_sha256"]),(PRIOR,IDEAL))
        self.assertEqual((r["recovered"],r["outside_full_graph_refused"],
                          r["prior_32_single_segment_refusals_retained"],r["prior_44_domain_zero_refusals_retained"]),
                         (24,8,32,44))
        for row in r["rows"]:
            if row["status"]=="recovered_conditional":
                self.assertEqual(row["selected_segment"]-row["adjacent_segment"],1)
                self.assertTrue(row["within_segment"])
                self.assertLessEqual(row["output_error_v"],r["voltage_limit_v"])
                self.assertLessEqual(row["current_error_a"],r["current_limit_a"])
            else:
                self.assertEqual(row["status"],"refused_outside_full_graph")
                self.assertEqual(row["input_v"],.1)
                self.assertLess(row["prior_candidate_current_a"],1e-6)
                self.assertNotIn("actual",row)
        self.assertFalse(r["actual_diode_switching_and_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
