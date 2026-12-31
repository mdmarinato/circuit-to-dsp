"""Do not infer complete channels or actual connector safety."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc047_intake import ROOT,HASHES,pinned

class BMC047IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc047-intake-672.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c39e87a76f42857590b0294251149c7305098355835a61d99f04c59763c58b1e")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["author_channel_count"],4)
        self.assertTrue(r["source_documented_MOTM_supply_silkscreen_reversed"])
        self.assertFalse(r["complete_numbered_channel_assignment_qualified"])
        self.assertFalse(r["physical_connector_pin_mapping_and_phantom_tolerance_qualified"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
    def test_catalog_and_missing_source(self):
        with TemporaryDirectory()as d:
            with self.assertRaises(ValueError):pinned(d)
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc047-balanced-outs")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc047-balanced-outs"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
