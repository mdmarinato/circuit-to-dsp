"""Preserve both original threshold statements and supply-specific resistor."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc070_intake import ROOT,HASHES,pinned
class BMC070IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-intake-1119.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["author_threshold_prose_v"],.012)
        self.assertAlmostEqual(r["ideal_threshold_forced_12v"],12/101)
        self.assertTrue(r["prose_threshold_conflict"])
        self.assertEqual(r["source_discharge_time_constant_s"],1.)
        self.assertEqual(r["source_output_series_ohm_by_supply_v"],{"12":2700,"15":3300})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["status"],"needs_review")
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc070-trigger-to-gate")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc070-trigger-to-gate"',1)[1].split("</details>",1)[0]
        for marker in ("0.012 V","0.118811881 V","HTTP 422","3.3 kΩ"):
            self.assertIn(marker,card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertEqual(len(r["repo_evidence"]),10)
        for marker in ("949 prose/divider","270/270","86/90","9/12","6 active-end censored"):
            self.assertIn(marker,card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
