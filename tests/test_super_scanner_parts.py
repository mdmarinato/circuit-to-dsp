"""Archived vendor contact drawing cannot establish actual footprint remapping."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_scanner_parts import ROOT,PART_DOCS

class SuperScannerPartsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-parts-599.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"96aa2c48e2f6ea93a7f088ad269b24917db1e3784d9f69355ab9b84c78dffd3d")
        r=json.loads(raw);self.assertEqual(len(r["source_part_orderable_by_ref"]),12)
        self.assertEqual({v["sha256"]for v in r["part_documents"].values()},{v[1]for v in PART_DOCS.values()})
        self.assertEqual(r["pot_manufacturer_document"]["taper"],"B linear")
        self.assertEqual(r["jack_document"]["vendor_drawing_switch_contact_pair"],[2,3])
        self.assertEqual(r["jack_document"]["source_PDF_switch_contact_pair"],[1,2])
        self.assertTrue(r["jack_document"]["same_number_mapping_conflicts"])
        self.assertTrue(r["different_pot_taper_control_refused"])
        self.assertFalse(r["actual_installed_part_and_native_footprint_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
