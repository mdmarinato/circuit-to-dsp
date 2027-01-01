"""Candidate functions never imply missing board pins."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_ota_candidates import ROOT
class BMC053OTACandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-ota-candidates-936.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"76ca4b89e8b8df65cc57307a8cad13c46575c2dcb93378568a56dd3ee3d1863a")
        r=json.loads(raw)
        self.assertEqual((r["candidate_role_agreements"],r["visible_node_agreements"]),(16,12))
        self.assertEqual({q["pin"]for q in r["rows"]if q["drawing_state"]=="unshown"},{"7","8","9","10"})
        self.assertEqual({q["pin"]for q in r["rows"]if q["drawing_state"]=="explicitly_open"},{"2","15"})
        self.assertFalse(r["actual_revision2_SMT_orderable_qualified"])
        self.assertFalse(r["unshown_buffer_pins_board_connectivity_qualified"])
        self.assertFalse(r["candidate_nonlinear_transfer_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
