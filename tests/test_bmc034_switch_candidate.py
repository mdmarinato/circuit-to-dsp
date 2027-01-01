"""Candidate roles and timing budget are not installed device qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_switch_candidate import ROOT
class BMC034SwitchCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-switch-candidate-965.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fb151c4c59e5a98b6fed03df694ac622436f7b4309d456f98975198d45672700")
        r=json.loads(raw)
        self.assertEqual(len(r["candidate_pin_roles"]),16)
        self.assertEqual(set(r["unshown_candidate_pin_functions_not_board_nets"]),{"6","7","10","11","12"})
        self.assertEqual(r["candidate_datasheet"]["device"],"DG202B not DG202CJN")
        self.assertEqual((r["candidate_parameters_at_15V"]["turn_on_room_max_ns"],r["candidate_parameters_at_15V"]["turn_off_room_max_ns"]),(300,200))
        self.assertTrue(r["timings"][1]["ideal_half_period_below_candidate_15V_max_on"])
        self.assertFalse(r["timings"][0]["candidate_fixture_supply_matches_nominal"])
        self.assertFalse(r["actual_installed_DG202CJN_and_real_clock_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
