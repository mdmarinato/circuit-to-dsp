"""Exact manufacturer links and partial observations with rights preserved."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_cgs304_intake import ROOT,HASHES,pinned

class CGS304IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/cgs304-intake-649.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e0f3d8e368781f621e32abe324b997e2d334044c9ccc5fe2f747e6ea08b5f9c0")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["manual_partial_topology"]["second_stage"],"inverting")
        self.assertIsNone(r["manual_partial_topology"]["actual_optional_population"])
        self.assertEqual((r["supply_capacitor_rating_PDF_V"],r["supply_capacitor_rating_BOM_V"]),(50,35))
        self.assertIsNone(r["installed_capacitor_voltage_rating_V"])
        self.assertFalse(r["drawing_redistributed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_catalog_and_missing_source(self):
        with TemporaryDirectory()as d:
            with self.assertRaises(ValueError):pinned(d)
        x=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        c=next(r for r in x["cases"]if r["id"]=="cgs304-dc-mixer-v3")
        self.assertEqual(c["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in c["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-cgs304-dc-mixer-v3"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        for name in ("summer-boundary-650","remote-feedback-651","remote-feedback-tl072-652","summer-tl072-653"):
            path="database/source-revision-audits/cgs304-"+name+".json"
            self.assertIn(path,c["repo_evidence"])
            self.assertIn(path,card)
            r=json.loads((ROOT/path).read_text())
            self.assertFalse(r["whole_circuit_DSP_qualified"])
            self.assertFalse(r["manufacturer_drawing_redistributed"])
        self.assertIn("84 AC refusals",c["observed"])
        self.assertIn("0.5003 V/V",card)
