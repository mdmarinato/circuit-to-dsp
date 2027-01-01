"""Source-bound omissions and literal gain discrepancy are not repaired."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc109_intake import ROOT,HASHES,pinned
class BMC109IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-intake-1003.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5eab222d997f3076b77b1fb822e110f886b5c06aa83100d4c73a4f2d1c9473fd")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_transistor_count"],4)
        self.assertIsNone(r["BOM_transistor_count"])
        self.assertEqual((r["author_prose_output_gain"],r["literal_ideal_noninverting_gain"]),(2.2,3.2))
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc109-vc-distortion")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc109-vc-distortion"',1)[1].split("</details>",1)[0]
        self.assertIn("2N3904",card);self.assertIn("3.2",card);self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        for phrase in ("173 visible","267 gain","6 exact transition","81 positive","4/6","49,152"):
            self.assertIn(phrase,card)
        for cp in range(1003,1018):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
