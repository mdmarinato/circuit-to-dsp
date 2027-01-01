"""Compiled exact decision words in the explicitly admitted raw-state subset."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_logic_vult import ROOT,SOURCE
class BMC107LogicVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-logic-vult-997.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"89be64933aa32bcf37b8be67c581fc8f3299a51249d8c13aa609ee22e6a3db35")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],sha256(SOURCE.encode()).hexdigest())
        self.assertEqual(r["scalar_comparisons_per_host"],49152)
        self.assertEqual(r["native_refusal_controls"],4)
        self.assertEqual(r["prior_weak_swing_logic_refusals_retained"],12)
        for q in r["rows"]:
            self.assertTrue(q["js_exact"]and q["native_exact"])
            self.assertEqual(q["js_trace_sha256"],q["native_trace_sha256"])
        self.assertFalse(r["actual_comparator_output_levels_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
