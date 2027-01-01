"""Original electret source retains resistor discrepancies and missing physical evidence."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc101_intake import ROOT,HASHES,MIC_LINK,pinned

class BMC101IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-intake-889.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"283846387ac791b5e96f082b6e35a8e5b4674e322345068ceede1609e6b722fa")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["author_capsule_link"],MIC_LINK)
        self.assertEqual(r["resistor_population_discrepancy"],{"drawing_fixed_100k":2,"BOM_fixed_100k":0,"drawing_fixed_10k":2,"BOM_fixed_10k":1,"actual_fitted":None})
        self.assertIsNone(r["actual_zener_selected"])
        self.assertEqual(r["visible_outputs"],["AUD","ENV","GT"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc101-electret-microphone")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com" in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc101-electret-microphone"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 422",card)
        self.assertIn("100 kΩ",card)
        self.assertIn("capsule",card)
        self.assertIn("AC94/135",card)
        self.assertIn("41 numeric refusals",card)
        self.assertIn("six above nominal",card)
        self.assertIn("53/49 mA",card)
        self.assertIn("AC486/486",card)
        self.assertIn("40 domain refusals",card)
        self.assertIn("104 row refusals",card)
        self.assertIn("fixture differs",card)
        self.assertEqual(len(r["repo_evidence"]),19)
        self.assertNotIn('class="scoped-reference"',card)
