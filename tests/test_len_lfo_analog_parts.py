"""Pinned maker facts and selected declared pad labels, not physical model proof."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_parts import ROOT,DOCS,LEDGER_SHA


class LenLfoAnalogPartsTests(TestCase):
    def test_reviewed_parts_and_bracket_ambiguity_preserved(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-parts-443.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "609059087bb0bf4d87ad028fa79a4cd64925447a7f7364c906b35af271894a9e")
        r=json.loads(raw)
        self.assertEqual(r["datasheets"],DOCS)
        self.assertEqual(r["ledger_sha256"],LEDGER_SHA)
        self.assertEqual(r["selected_numbered_pad_count"],34)
        self.assertEqual(len(r["anonymous_pot_pads"]),4)
        self.assertTrue(all(p["plated"] and not p["net_declared"] for p in r["anonymous_pot_pads"]))
        a=r["datasheet_review"]["alpha_rate_pot"]
        self.assertEqual(a["electrical_terminals"],[1,2,3])
        self.assertTrue(a["geometry_consistent_with_bracket"])
        self.assertFalse(a["bracket_electrical_role_verified"])
        self.assertFalse(a["rotation_resistance_curve_verified"])
        self.assertFalse(r["datasheet_review"]["central_npn"]["exact_packaged_spice_model_obtained"])
        self.assertFalse(r["datasheet_review"]["mountain_switch"]["maker_contact_diagram_obtained"])
        self.assertTrue(r["original_anonymous_electrical_pad_refusal_retained"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
