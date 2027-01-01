"""Original source revision and textual/visual distinctions."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc062_intake import ROOT,HASHES,pinned

class BMC062IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc062-intake-655.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4f80bef4fcf5a8da4c0b94ec4ecba756cf23ad95201bdf07edfb290059310f9f")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual((r["source_documented_correct_second_feedback_ohm"],r["early_PCB_second_feedback_silkscreen_ohm"]),(220000,100000))
        self.assertIsNone(r["installed_feedback_ohm"])
        self.assertEqual((r["supply_bypass_drawing_F"],r["supply_bypass_BOM_F"]),(1e-8,1e-7))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_catalog_and_missing_source(self):
        with TemporaryDirectory()as d:
            with self.assertRaises(ValueError):pinned(d)
        x=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        c=next(c for c in x["cases"]if c["id"]=="bmc062-simple-blend")
        self.assertEqual(c["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in c["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc062-simple-blend"',1)[1].split("</details>",1)[0]
        self.assertIn('class="scoped-reference" href="ideal-loaded-blend.html"',card)
        self.assertIn('not complete hardware',card)
        for name in ("loaded-blend-656","loaded-tl074-657"):
            path="database/source-revision-audits/bmc062-"+name+".json"
            self.assertIn(path,c["repo_evidence"])
            self.assertIn(path,card)
            r=json.loads((ROOT/path).read_text())
            self.assertFalse(r["whole_circuit_DSP_qualified"])
            self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertIn("72 case refusals",c["observed"])
        self.assertIn("active endpoint divider 1/3, midpoint 1/4",card)
