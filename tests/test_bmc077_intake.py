"""Six-bit full-scale endpoint and conflicting feedback pin references stay explicit."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc077_intake import ROOT,HASHES,pinned
class BMC077IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc077-intake-1154.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["code_range"],[0,63])
        self.assertEqual(r["ideal_full_code_63_unamplified_v"],4.921875)
        self.assertEqual(r["ideal_unamplified_5v_LSB"],.078125)
        self.assertEqual((r["source_100k_feedback_ground_prose_pin"],r["source_drawn_ground_feedback_pin"]),(7,2))
        self.assertTrue(r["source_pin_reference_conflict"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc077-parallel-dac")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc077-parallel-dac"',1)[1].split("</details>",1)[0]
        for marker in ("4.921875 V","pin 7","pin 2","HTTP 422"):
            self.assertIn(marker,card)
        self.assertNotIn('class="scoped-reference"',card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
