"""Keep candidate supplier pin match separate from fitted behavior."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc075_cd4066_reference import ROOT,PRIOR,PDF_SHA,measure


class BMC075CD4066ReferenceTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-cd4066-reference-739.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6483c48db7b4a675b2106752e6352b958c21a31177aaab6b061ff11aac513a6f")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["datasheet_sha256"]),(PRIOR,PDF_SHA))
        self.assertEqual(r["visible_roles_match"],{"transfer":"C","reset":"A","discharge_first":"B","discharge_second":"D"})
        self.assertEqual(r["candidate_supply_pins"],{"VDD":14,"VSS":7})
        self.assertEqual(r["source_supply_v"],[0,12])
        self.assertEqual(r["candidate_signal_range_at_source_supply_v"],[0,12])
        self.assertEqual(r["recommended_continuous_signal_mA"],10)
        self.assertEqual(r["datasheet_recommended_supply_table_v"],[3,18])
        self.assertEqual(r["datasheet_recommended_supply_footnote_v"],[3,24])
        self.assertFalse(r["ron_and_control_high_exact_12v_table_obtained"])
        self.assertFalse(r["actual_manufacturer_grade_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as temp:
            with self.assertRaises(ValueError):measure(temp)
