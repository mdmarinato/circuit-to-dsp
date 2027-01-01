"""Candidate compatibility does not resolve artwork/BOM identity conflict."""
import json
from unittest import TestCase
from scripts.check_bmc114_dual_candidates import ROOT,PINS,SOURCES
class BMC114DualCandidatesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-dual-candidates-1059.json").read_text())
        self.assertEqual(r["candidate_sha256"],SOURCES)
        self.assertEqual(r["candidate_same_numbered_roles"],{str(k):v for k,v in PINS.items()})
        self.assertEqual((r["artwork_label"],r["bom_label"]),("TL062P","TL072"))
        self.assertEqual(r["condition"]["forced_rails_v"],15)
        for name,current in r["candidate_typical_supply_current_a_per_amplifier"].items():
            self.assertAlmostEqual(r["candidate_typical_two_amplifier_10ohm_drop_v"][name],20*current)
        self.assertFalse(r["actual_installed_identity_native_pin_netlist_real_rail_drop_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
