"""Candidate same roles do not resolve differing artwork and BOM."""
import json
from unittest import TestCase
from scripts.check_bmc116_quad_candidates import ROOT,HASHES,PINS
class BMC116QuadCandidatesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-quad-candidates-1090.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],HASHES)
        self.assertEqual(r["candidate_pin_roles"],{str(k):v for k,v in PINS.items()})
        self.assertEqual((r["source_artwork_label"],r["source_bom_label"]),("TL064P","TL074"))
        for name,current in r["at_15v_no_load_25c_typical_current_a_per_amplifier"].items():
            self.assertAlmostEqual(r["conditional_four_amplifier_10ohm_drop_v"][name],40*current)
        self.assertFalse(r["actual_installed_quad_12v_comparator_output_recovery_and_bandwidth_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
