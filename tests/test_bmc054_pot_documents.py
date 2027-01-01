"""Candidate midpoint interval does not imply fitted terminal remap or taper."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_pot_documents import ROOT,DUAL_SHA,SINGLE_SHA

class BMC054PotDocumentTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-pot-documents-925.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f313b1c442f38e2bc57273689dc5c273be8b560b42b8a73bc23cb4072bc01b08")
        r=json.loads(raw)
        self.assertEqual((r["dual_candidate_pdf_sha256"],r["single_candidate_pdf_sha256"]),(DUAL_SHA,SINGLE_SHA))
        self.assertEqual(r["candidate_A_V12_over_V13_interval"],[.1,.25])
        self.assertEqual(r["candidate_B_V12_over_V13_interval"],[.4,.6])
        self.assertEqual(r["conditional_LEV_wiper_over_ground_unloaded_midpoint_interval"],[.75,.9])
        self.assertFalse(r["dual_placement_has_numbered_physical_gang_contacts"])
        self.assertFalse(r["right_HVOL_contact_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
