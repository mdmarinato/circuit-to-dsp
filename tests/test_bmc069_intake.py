"""Original RC constant is not a measured trigger width."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc069_intake import ROOT,HASHES,pinned
class BMC069IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-intake-1109.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_input_RC_s"],.001)
        self.assertAlmostEqual(r["isolated_ideal_5v_step_above_threshold_s"],.0037396517794873593)
        self.assertTrue(r["source_package_discrepancy"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=2"]["status"],"needs_review")
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc069-gate-to-trigger")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc069-gate-to-trigger"',1)[1].split("</details>",1)[0]
        self.assertIn("3.73965 ms",card)
        self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertEqual(len(r["repo_evidence"]),10)
        for marker in ("24/24","144/144","432/432","98,304","72/72","106 sample-state mismatches","physical trigger-width"):
            self.assertIn(marker,card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
