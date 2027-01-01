"""Source identity and explicit discrepancy guard."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc059_intake import ROOT,HASHES,pinned
class BMC059IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-intake-949.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9d70eaed5661c4696411157bd268b56826db40a9cb2024dfd8e19573ed6c012e")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["comparator_counts_by_output"],{"3MX":2,"5MX":4,"8MX":7})
        self.assertEqual(r["output_feedback_ohm"],{"drawing_12V":47000,"author_BOM_15V_alternative":62000})
        self.assertEqual(r["bypass_discrepancy"],{"schematic_prose_f":1e-8,"BOM_f":1e-7,"visible_count":6,"actual_fitted_f":None})
        self.assertIsNone(r["threshold_ladder_endpoint_tap"]["actual"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc059-multipwm")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc059-multipwm"',1)[1].split("</details>",1)[0]
        self.assertIn("47 kΩ",card);self.assertIn("62 kΩ",card);self.assertIn("HTTP 422",card)
        self.assertIn('167 visible',card)
        self.assertIn('12,288 scalar comparisons',card)
        self.assertIn('30 tie refusals',card)
        self.assertIn('108 refusals',card)
        self.assertIn('supply216/216',card)
        self.assertIn('adjacent-center routing mutation refused',card)
        self.assertEqual(len(r['repo_evidence']),11)
        self.assertEqual(len(r['assets']),3)
        self.assertNotIn('class="scoped-reference"',card)
