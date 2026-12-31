"""Exact pinned Dual Analog LFO intake receipt with original PCB syntax refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_intake import ROOT,HASHES,GIT_HASHES,REVISION


class LenLfoAnalogIntakeTests(TestCase):
    def test_original_source_receipt_preserves_strict_refusal(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-intake-438.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "71ac9b68a511edc33f219b26297aa89c841e16742259ae8f430cfd66d253231b")
        r=json.loads(raw)
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        a=r["literal_unique_contact_inventory"]
        self.assertEqual((a["components"],a["nets"],a["contacts"]),(80,51,234))
        self.assertEqual(a["declared_missing_from_xml"],[])
        self.assertEqual(a["observed_without_unit_declaration"],[])
        self.assertEqual(a["explicitly_excluded_refs"],["A1"])
        self.assertEqual(r["strict_schematic"]["status"],"observed")
        self.assertTrue(r["strict_schematic"]["coverage"]["all_declared_contacts_represented"])
        self.assertEqual(r["strict_board"]["status"],"refused")
        self.assertEqual(r["anonymous_board_pads"]["status"],"refused")
        self.assertIn("Expected a quoted",r["strict_board"]["reason"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
