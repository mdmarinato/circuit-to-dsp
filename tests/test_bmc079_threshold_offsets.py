"""Preserve rail variants and independent gang-fraction assumptions."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc079_threshold_offsets import ROOT,PRIOR,CONFIGS,FRACTIONS,BUFFERS,reference


class BMC079ThresholdOffsetTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-threshold-offsets-749.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"513b8a2ff5ca07f2fc782ceff6e582a025a9f1adccddf06f1f0e5b2d90455ee5")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],84)
        self.assertEqual({((x["forced_rail_v"],x["rail_resistor_ohm"]),tuple(x["electrical_fractions"]),x["hypothetical_buffer_v"])for x in r["rows"]},
                         set(itertools.product(CONFIGS,FRACTIONS,BUFFERS)))
        for row in r["rows"]:
            want=reference(row["forced_rail_v"],row["rail_resistor_ohm"],row["hypothetical_buffer_v"],row["electrical_fractions"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["limit_v"])
            self.assertTrue(row["ordered_thresholds"])
        self.assertGreater(r["wrong_rail_error_v"],1.)
        self.assertFalse(r["actual_dual_gang_matching_and_taper_qualified"])
        self.assertFalse(r["actual_comparator_and_gate_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
