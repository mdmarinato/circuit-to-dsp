"""Exact native Quad VCA original source and refusal preservation."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_intake import ROOT,HASHES,GIT_HASHES,REVISION

class LenVCA4IntakeTests(TestCase):
    def test_pinned_original_complete_dependency_intake(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-intake-481.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"73b8a11bd3d9dff14b067e95ff27a1d05e92fd4c51e1f7707c9239be35bd198f")
        d=json.loads(raw)
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(d["source_sha256"],HASHES)
        self.assertEqual(d["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(d["native_dependencies"]["reachable_file_count"],3)
        c=d["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(119,83,398,398))
        self.assertEqual(c["declared_missing_from_xml"],[])
        self.assertEqual(c["observed_without_unit_declaration"],[])
        self.assertEqual(d["strict_schematic"]["status"],"refused")
        self.assertEqual(d["strict_board"]["status"],"refused")
        pads=d["anonymous_board_pads"]["inventory"]
        self.assertEqual(sum(v["type"]=="np_thru_hole" for v in pads),4)
        self.assertEqual(sum(v["type"]=="thru_hole" for v in pads),17)
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
