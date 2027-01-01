"""Keep author link, vendor terminal roles and physical uncertainty distinct."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc103_jack_document import ROOT, PRIOR, JACK_SHA, AUTHOR_LINK, measure


class BMC103JackDocumentTest(TestCase):
    def test_receipt(self):
        raw = (ROOT / "database/source-revision-audits/bmc103-jack-document-702.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "2d52e39fa47669b62660e68c340144190cd0066bd12fe3945e8bec468631ffc4")
        r = json.loads(raw)
        self.assertEqual(r["intake_sha256"], PRIOR)
        self.assertEqual(r["vendor_drawing_sha256"], JACK_SHA)
        self.assertEqual(r["author_part_url"], AUTHOR_LINK)
        self.assertEqual((r["vendor_mpn"], r["vendor_sku"], r["bom_quantity"]),
                         ("PJ-323M", "A-2557", 8))
        self.assertEqual(r["vendor_drawing_numbered_roles"],
                         {"3": "sleeve", "4": "tip", "5": "normally_closed_tip_contact"})
        self.assertEqual(r["vendor_drawing_closed_pair"], [4, 5])
        self.assertFalse(r["author_symbol_numbered_contacts_visible"])
        self.assertFalse(r["native_footprint_remap_qualified"])
        self.assertFalse(r["actual_contact_and_assembly_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                measure(temp)
