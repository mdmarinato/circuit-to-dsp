"""Keep BMC117 author identity distinct from the conflicting PDF cover."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc117_intake import ROOT,HASHES,pinned
class BMC117IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-intake-1099.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["author_project_number"],r["pdf_cover_number"]),("BMC117","BMC116"))
        self.assertTrue(r["cover_label_conflict"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["status"],"needs_review")
        self.assertFalse(r["original_program_link_found"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc117-simple-square-vco")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc117-simple-square-vco"',1)[1].split("</details>",1)[0]
        self.assertIn("BMC116",card)
        self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertEqual(len(r["repo_evidence"]),10)
        for marker in ("144/144","60/60","42/42","490 candidate","63/63","ground plane omitted","No recovered firmware"):
            self.assertIn(marker,card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
