"""Original dual triple buffer retains raw input normal and BOM discrepancies."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc066_intake import ROOT,HASHES,pinned

class BMC066IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-intake-879.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d5c1e55101d34c03eed21aaad13dc99f8fc68c8f1f2e91935f06de243e63b9e8")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(len(r["visible_three_outputs_each"]),6)
        self.assertEqual(r["power_bypass_discrepancy"],{"drawing_and_prose_f":1e-8,"BOM_f":1e-7,"actual_fitted":None})
        self.assertEqual((r["BOM_TL072_count"],r["BOM_DIP_socket_count"]),(1,2))
        self.assertTrue(r["author_board_trace_image_omits_ground_connections"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc066-2x3-buffer")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"] if "bartonmusicalcircuits.com" in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc066-2x3-buffer"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 422",card)
        self.assertIn("0.01",card)
        self.assertIn("DC48/58",card)
        self.assertIn("six necessary rail refusals",card)
        self.assertIn("196,608 comparisons",card)
        self.assertIn("RC72/72",card)
        self.assertEqual(len(r["repo_evidence"]),10)
        self.assertNotIn('class="scoped-reference"',card)
