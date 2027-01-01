"""Retain candidate segment-boundary refusals without loosening prior ideal checks."""
import json
from hashlib import sha256
from collections import Counter
from unittest import TestCase
from scripts.check_bmc097_candidate_rectifier_dc import ROOT,PRIOR,TL072_SHA,TL074_SHA


class BMC097CandidateRectifierDCTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-candidate-rectifier-dc-730.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"07bdbc1322deb66bf58b8e9815761dc3d2e2cef7d464f7f09e46189725255a0a")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["model_sha256"],{"TL072":TL072_SHA,"TL074":TL074_SHA})
        self.assertEqual((r["passes"],len(r["rows"]),r["out_of_segment_refusals"],r["prior_below_above_zero_refusals_retained"]),
                         (208,240,32,44))
        self.assertEqual(Counter((x["input_v"],x["branch"])for x in r["rows"]if not x["pass"]),
                         {(.1,"bypass"):8,(.5,"bypass"):8,(1.,"bypass"):8,(5.,"bypass"):8})
        for row in r["rows"]:
            self.assertEqual(row["pass"],row["within_graph_segment"] and row["output_error_v"]<=r["voltage_limit_v"]
                             and row["current_error_a"]<=r["current_limit_a"])
        self.assertFalse(r["original_POLY_native_engine_qualified"])
        self.assertFalse(r["actual_diode_switching_and_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
