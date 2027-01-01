"""Original source and absolute-difference stage not silently normalized."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc113_intake import ROOT,HASHES,pinned
class BMC113IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-intake-1019.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c9c51d9f69eb5b5481550ff9ab99a9abdd3ae04ccf145addbf959e286457b049")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["outputs"],["LOW","HIGH","+SUM","-SUM","A-B","ABS_DIF"])
        self.assertEqual(r["absolute_difference_drawn_direct_feed_ohm"],200000)
        self.assertTrue(r["literal_gain_requires_independent_check"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc113-voltage-compute")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc113-voltage-compute"',1)[1].split("</details>",1)[0]
        self.assertIn("ABS_DIF",card);self.assertIn("200 kΩ",card);self.assertIn("HTTP 422",card)
        self.assertNotIn('class="scoped-reference"',card)
        for phrase in ("150 visible","half-magnitude","12 reverse-current","24/24","48 source-loading"):
            self.assertIn(phrase,card)
        for cp in range(1019,1028):
            self.assertTrue(any(s.endswith(f"-{cp}.json")for s in r["repo_evidence"]))
