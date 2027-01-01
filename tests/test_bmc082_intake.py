"""Original source and cascade normal boundary."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc082_intake import ROOT,HASHES,pinned
class BMC082IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-intake-970.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4d3c01d143e659920cd32ec1f4b9e534b4c4199b5bcc70e7543261ad60300444")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_jack_normals"],[["OUT1","IN2"],["OUT2","IN3"],["OUT3","IN4"]])
        self.assertEqual(r["bypass_discrepancy"],{"drawing_and_prose_f":1e-8,"BOM_f":1e-7,"count":4,"actual":None})
        self.assertTrue(r["PCB_render_omits_ground_connections"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc082-quad-triangle-doubler")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc082-quad-triangle-doubler"',1)[1].split("</details>",1)[0]
        self.assertIn("PJ-323M",card);self.assertIn("HTTP 422",card)
        self.assertIn('158 visible',card)
        self.assertIn('core54/60',card)
        self.assertIn('replay60/60',card)
        self.assertIn('negative drawn-polarity bias warning',card)
        self.assertIn('six domain and one rail refusal retained',card)
        self.assertEqual(len(r['repo_evidence']),9)
        self.assertEqual(len(r['assets']),4)
        self.assertNotIn('class="scoped-reference"',card)
