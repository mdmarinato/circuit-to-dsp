"""Both capacitor options and forbidden-latch input remain unresolved."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc071_intake import ROOT,HASHES,pinned
class BMC071IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-intake-1129.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertTrue(r["ceramic_capacitor_conflict"])
        self.assertEqual((r["source_drawn_ceramic_f"],r["source_BOM_ceramic_f"]),(1e-8,1e-7))
        self.assertAlmostEqual(r["BOM_input_time_constant_s"]/r["drawn_input_time_constant_s"],10.)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["actual_fitted_capacitors_simultaneous_set_reset_resolution_and_initial_state_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc071-dual-sr-latch")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc071-dual-sr-latch"',1)[1].split("</details>",1)[0]
        for marker in ("0.01 µF","0.1 µF","HTTP 422","Simultaneous Set/Reset"):
            self.assertIn(marker,card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertEqual(len(r["repo_evidence"]),12)
        for marker in ("1,924","6,912","598,016","96 raw sign mismatches","32,768 untabulated","2.713 ms","seven .01 labels"):
            self.assertIn(marker,card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
