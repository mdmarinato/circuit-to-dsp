"""Original BMC030 separate input and output roles, alternate rail options."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc030_intake import ROOT,HASHES,pinned

class BMC030IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-intake-849.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"09724e4a897d1b2f72f9eeec76731d741f0770b77be1422cc81c8a8087906516")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["external_inputs"],["IN","R.IN"])
        self.assertEqual(r["outputs"],["A.OUT","ENV","GATE","R.OUT","SQ"])
        self.assertEqual(r["document_discrepancy_470k"]["prose_first"],"capacitor")
        self.assertEqual(r["document_discrepancy_470k"]["drawing"],"resistor")
        self.assertIsNone(r["document_discrepancy_470k"]["physical_fitted"])
        self.assertTrue(r["power_connector_and_bypass_wiring_not_shown"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc030-guitar-input")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc030-guitar-input"',1)[1].split("</details>",1)[0]
        self.assertIn("470K capacitor",card)
        self.assertIn("Power connector",card)
        self.assertIn("480/480",card)
        self.assertIn("96 refused",card)
        self.assertNotIn('class="scoped-reference"',card)
