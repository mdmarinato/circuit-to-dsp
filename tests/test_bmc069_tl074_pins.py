"""Candidate package resolves role ordering, not fitted package or recovery."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc069_tl074_pins import ROOT,SHA,PINS,measure
class BMC069TL074PinsTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-tl074-pins-1115.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(r["candidate_pin_roles"],json.loads(json.dumps(PINS)))
        self.assertEqual(set(r["original_visible_pin_roles"]),set(map(str,range(1,15))))
        self.assertEqual(r["original_bom_package_note"],"8 Pin DIP")
        self.assertEqual(r["original_socket_note"],"14 pin DIP")
        self.assertEqual(r["candidate_recommended_input_at_forced_plus_minus_12v"],[-8.,12.1])
        self.assertAlmostEqual(r["conditional_four_amp_10ohm_rail_drop_v"],.056)
        self.assertFalse(r["actual_installed_variant_and_open_loop_recovery_shared_package_supply_and_native_contacts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):measure(ROOT/"missing-candidate.pdf")
