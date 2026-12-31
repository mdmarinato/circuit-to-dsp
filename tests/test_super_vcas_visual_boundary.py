"""Keep conflicting original values and a visible numbered-pin boundary."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_visual_boundary import ROOT, compare, bom_rows
from scripts.check_super_svfs_v2164 import PINS

class SuperVCAsVisualBoundaryTest(TestCase):
    def test_receipt(self):
        raw = (ROOT/"database/source-revision-audits/super-vcas-visual-630.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "8b802ee7aea2252e211496d25a423dcae82f1bba8c6f45f81a15e9bf13dbc674")
        r = json.loads(raw)
        self.assertEqual((r["root_R1_PDF_ohm"], r["root_R1_BOM_ohm"]), (2000, 1000))
        self.assertIsNone(r["R1_installed_value"])
        self.assertIsNone(r["template_physical_suffix_mapping"])
        self.assertEqual(r["template_vca_visible_pin_roles_match_candidate_family"], 16)
        self.assertEqual(r["template_output_jack_symbol_pins_tip_normal_ground"], [2,1,3])
        self.assertEqual(len(r["BOM_DNP_instances"]), 4)
        self.assertEqual(len(r["negative_controls"]), 3)
        for k in ("manufacturer_or_orderable_suffix_qualified", "native_pin_or_copper_correspondence_qualified",
                  "whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])

    def test_incomplete_or_duplicate_BOM_is_refused(self):
        row = b"Comment,Designator\n1k,R1\n"
        self.assertEqual(bom_rows(row), {"R1":"1k"})
        with self.assertRaises(ValueError):
            compare(row, PINS)
        with self.assertRaises(ValueError):
            bom_rows(row+b"2k,R1\n")
