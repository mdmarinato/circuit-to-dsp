"""Both author gate divider options, no assumed exact 5 V output."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc079_gate_divider import ROOT,PRIOR,reference


class BMC079GateDividerTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-gate-divider-751.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7f233148612147163c0dd8dd279b557f86e0ff304fe2bc8413f706d9cd342db4")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],40)
        for row in r["rows"]:
            self.assertEqual(row["documented_series_ohm"],2700 if row["documented_rail_v"]==12 else 3300)
            want=reference(row["documented_series_ohm"],row["forced_post_diode_v"],row["load_ohm"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertAlmostEqual(r["nominal_unloaded_forced_output_v"]["12"],12*2200/4900)
        self.assertAlmostEqual(r["nominal_unloaded_forced_output_v"]["15"],6.)
        self.assertGreater(r["wrong_12v_divider_in_15v_variant_error_v"],.7)
        self.assertFalse(r["actual_comparator_diode_and_LED_loading_qualified"])
        self.assertFalse(r["exact_5v_gate_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
