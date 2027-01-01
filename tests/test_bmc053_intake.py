"""Respect distinct author revisions, OTA network and bypass discrepancies."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc053_intake import ROOT,HASHES,pinned
class BMC053IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-intake-929.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"850c891e04b68310c0d566d6048f2b8331df3a861ce3995676191dd40b54c382")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["revision1_BOM_package"],r["revision2_BOM_package"]),("16pin DIP","16pin SMT"))
        self.assertEqual(r["revision1_visible_OTA_input_network"]["audio_feed_ohm"],4700)
        self.assertEqual(r["revision2_visible_OTA_input_network"]["audio_feed_ohm"],100000)
        self.assertEqual(r["bypass_population_discrepancy"],{"rev1_drawing":8,"rev1_BOM":6,"rev2_drawing":8,"rev2_BOM":6,"actual_fitted":None})
        self.assertTrue(all(v["/circuit-graph"]["http"]==422 and v["/convert"]["http"]==422 for v in r["author_pdf"].values()))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc053-four-quadrant-multiplier-panner")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc053-four-quadrant-multiplier-panner"',1)[1].split("</details>",1)[0]
        self.assertIn("DIP",card);self.assertIn("SMT",card);self.assertIn("HTTP 422",card)
        self.assertIn('215 incidences',card)
        self.assertIn('AC216/216',card)
        self.assertIn('power432/432',card)
        self.assertIn('324 hypothetical',card)
        self.assertIn('differential180/180',card)
        self.assertEqual(len(r['repo_evidence']),10)
        self.assertEqual(len(r['assets']),5)
        self.assertNotIn('class="scoped-reference"',card)
