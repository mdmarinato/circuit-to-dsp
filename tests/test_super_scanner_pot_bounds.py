"""Declared manufacturer tolerance conditions, not a measured shaft fit."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_scanner_pot_bounds import ROOT,segments,reference,POT_SHA

class SuperScannerPotBoundsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-pot-bounds-600.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"12e37d971155f8e5e6e6e7bf767b18ddb322c187fc07660cff103e95209c325f")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(33,33))
        self.assertEqual(r["author_archived_P0915N_document_sha256"],POT_SHA)
        self.assertGreater(r["conditional_R5_midpoint_total_variation_output_span_V"],.2)
        self.assertFalse(r["actual_shaft_angle_and_residual_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_electrical_segments(self):
        self.assertEqual(segments(80000,"low_20_ohm"),(79980,20))
        self.assertEqual(segments(120000,"high_20_ohm"),(20,119980))
        self.assertAlmostEqual(reference(3,0,segments(100000,"mid"),segments(100000,"low_ideal"))[3],0.)
