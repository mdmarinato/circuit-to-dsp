"""Conditional manufacturer scale boundary: reject out of published range."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_nominal_boundary_bridge import ROOT,PRIOR_SHA,PART_SHA,currents

class LenVCA4NominalBoundaryBridgeTests(TestCase):
    def test_conditional_bridge_and_refusal_population(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-nominal-boundary-bridge-497.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5c538a8afc65b26aaaecdc51ea4f8ea5dccc6412d69e6df82448fd1d2c928f17")
        d=json.loads(raw)
        self.assertEqual(d["control_receipt_sha256"],PRIOR_SHA)
        self.assertEqual(d["manufacturer_receipt_sha256"],PART_SHA)
        self.assertEqual(d["eligible_prior_rows"],32)
        refused={v["prior_row_index"] for v in d["refused_before_output_simulation"]}
        self.assertEqual(len(refused),32)
        self.assertEqual(len(d["rows"]),96)
        self.assertEqual(d["output_comparisons"],1152)
        self.assertTrue(all(v["prior_row_index"] not in refused and v["pass_output_only"] for v in d["rows"]))
        self.assertFalse(d["actual_SSI2164_gain_qualified"])
        self.assertFalse(d["actual_SSI2164_control_loading_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
    def test_boundary_refuses_extrapolation(self):
        self.assertEqual(len(currents([-100,0,10,20])),4)
        for v in (-100.0001,20.0001):
            with self.assertRaises(ValueError):currents([0,1,2,v])
