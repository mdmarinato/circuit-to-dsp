"""Candidate 5 V parameters and explicit passive release refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_cd4066_candidate import ROOT
class BMC050CD4066CandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-cd4066-candidate-943.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a6002d53747dd7167c17c90edfa2a8d7023c11a2fdffa4f5b5c23c3dcb747188")
        r=json.loads(raw)
        self.assertEqual((len(r["candidate_pin_roles"]),len(r["visible_schematic_contact_roles"])),(14,8))
        self.assertEqual(set(r["unshown_candidate_functions_not_board_nets"]),{"1","2","10","11","12","13"})
        self.assertEqual((r["candidate_high_spec_reached"],r["passive_release_outside_recommended"]),(4,12))
        p=r["candidate_5V"]
        self.assertEqual((p["peak_ron_25C_typ_ohm"],p["peak_ron_25C_max_ohm"],p["peak_ron_125C_max_ohm"]),(470,1050,1300))
        self.assertTrue(p["advertised_125ohm_typ_is_15V_not_5V"])
        self.assertFalse(r["actual_board_pin_mapping_qualified"])
        self.assertFalse(r["actual_switch_threshold_timing_clamp_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
