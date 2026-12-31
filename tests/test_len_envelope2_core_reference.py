"""Exact independent bounded code reference vs actual original extracted host core."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_core_reference import ROOT,PRIOR_SHA,FRESH,SCENARIOS


class LenEnvelope2CoreReferenceTests(TestCase):
    def test_exact_original_and_fresh_state_trace_population(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-core-reference-456.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "d4387d6c4610e9c356db76e4cd7c167a08b6f3357a07cd33e7f5d7cc62ed184f")
        r=json.loads(raw)
        self.assertEqual(r["prior_host_receipt_sha256"],PRIOR_SHA)
        self.assertEqual([v["scenario"] for v in r["rows"]],list(SCENARIOS)+list(FRESH))
        self.assertEqual(sum(v["frames"] for v in r["rows"]),73286)
        self.assertEqual(sum(v["lane_comparisons"] for v in r["rows"]),146572)
        for v in r["rows"]:
            self.assertEqual(v["mismatch_count"],0)
            self.assertEqual(v["reference_output_sha256"],v["bound_execution"]["actual_output_sha256"])
            self.assertEqual(v["out_of_nominal_12bit_samples"],0)
        self.assertTrue(r["negative_control"]["refused"])
        self.assertGreater(r["negative_control"]["different_frames"],0)
        self.assertFalse(r["AVR_integer_promotion_equivalence_verified"])
        self.assertFalse(r["hardware_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
