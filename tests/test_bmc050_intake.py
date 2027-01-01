"""Source refusal and exact drawing/prose discrepancy."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc050_intake import ROOT,HASHES,pinned
class BMC050IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-intake-939.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"69c57a49737a50a26e0461c1111d0b6bb91326f67ea40d3a911c40212902a877")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["output_wirepads"],["D","S","G","T"])
        self.assertNotEqual(r["visible_sample_tap"]["drawing"],r["visible_sample_tap"]["prose"])
        self.assertIsNone(r["visible_sample_tap"]["actual"])
        self.assertEqual(r["CD4066_unshown_pins"],[1,2,10,11,12,13])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc050-manual-voltage")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc050-manual-voltage"',1)[1].split("</details>",1)[0]
        self.assertIn("before",card);self.assertIn("after",card);self.assertIn("HTTP 422",card)
        self.assertIn('87 visible',card)
        self.assertIn('AC486/486',card)
        self.assertIn('36/36 candidate supply-current condition refusals',card)
        self.assertIn('all 12 release minima',card)
        self.assertEqual(len(r['repo_evidence']),10)
        self.assertEqual(len(r['assets']),3)
        self.assertNotIn('class="scoped-reference"',card)
