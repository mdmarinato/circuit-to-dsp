"""Pinned native source intake without assembled-device certification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_intake import ROOT,HASHES,GIT_HASHES,REVISION

class LenVCFSVIntakeTests(TestCase):
    def test_exact_original_intake(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-intake-466.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c8a050c5a6494cdb3afdf03a05a2bf63056f91496784bf96b3d8104ab357b3f0")
        d=json.loads(raw)
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(d["source_sha256"],HASHES)
        self.assertEqual(d["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(d["native_dependencies"]["reachable_file_count"],2)
        c=d["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(83,57,229,229))
        self.assertEqual(c["declared_missing_from_xml"],[])
        self.assertEqual(c["observed_without_unit_declaration"],[])
        self.assertEqual(d["strict_schematic"]["status"],"refused")
        self.assertEqual(d["strict_board"]["status"],"refused")
        pads=d["anonymous_board_pads"]["inventory"]
        self.assertEqual(sum(p["type"]=="np_thru_hole" for p in pads),4)
        self.assertEqual(sum(p["type"]=="thru_hole" for p in pads),10)
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
