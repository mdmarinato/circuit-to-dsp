"""Original shared-bank sequencer and conflicting fine-range descriptions."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc112_intake import ROOT,HASHES,pinned
class BMC112IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-intake-1031.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"934c3c858a9c768b8154e8855fde6b44bbd0f811632bb1b21850ed39fdf713ba")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["divisors"],[1,2,4,8])
        self.assertEqual((r["author_fine_range_p2_v"],r["author_fine_range_p3_v"]),(2.6,2.7))
        self.assertAlmostEqual(r["unloaded_track_nominal_fine_v"],25/9)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc112-divided-step-sequencer")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc112-divided-step-sequencer"',1)[1].split("</details>",1)[0]
        self.assertIn("CD4024",card);self.assertIn("2.77778",card);self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        for phrase in ("61 candidate","1,268/1,268","30 LOW load refusals","72/72","-4.948"):
            self.assertIn(phrase,card)
        for cp in range(1031,1038):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
        for phrase in ("1,268 exact","72/72","42/42","14 common"):
            self.assertIn(phrase,card)
        for cp in range(1039,1044):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
