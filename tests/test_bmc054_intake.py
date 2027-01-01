"""Source refusal and unresolved right headphone-volume contact assignment."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc054_intake import ROOT,HASHES,pinned
class BMC054IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-intake-909.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9e2e9cc79db55a1d1caff821c95f4c651ad799ccc65d9027b89ff2adeb065034")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["input_count"],r["visible_DC_outputs"],r["visible_AC_headphone_outputs"]),(4,["LO","RO"],["HL","HR"]))
        self.assertTrue(r["right_HVOL_drawing"]["2_1_visible_stub_without_clear_connection"])
        self.assertFalse(r["right_HVOL_drawing"]["actual_contact_net_assignment_qualified"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc054-stereo-output")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc054-stereo-output"',1)[1].split("</details>",1)[0]
        self.assertIn("HVOL",card)
        self.assertIn("HTTP 422",card)
        self.assertIn("40,960 comparisons",card)
        self.assertIn("eight 16 Ω/20 kHz phase refusals",card)
        self.assertIn("44 refusals",card)
        self.assertIn("AC204/252",card)
        self.assertIn("strict isolation 0/2",card)
        self.assertIn("24,576 comparisons",card)
        self.assertIn("RC108/108",card)
        self.assertEqual(len(r["repo_evidence"]),19)
        self.assertNotIn('class="scoped-reference"',card)
