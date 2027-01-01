"""Original BMC115 registration preserves missing BOM components."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc115_intake import ROOT,HASHES,pinned
class BMC115IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc115-intake-1063.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7f1bd09c2659cf1dbf4f0e00b7184cd069dbc7cdbd38bcae6a2eae7104ba75e7")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["drawn_signal_feed_ohm"],r["prose_second_signal_feed_ohm"]),(120000,100000))
        self.assertEqual(r["drawn_missing_from_bom"],{"100pF":1,"2200_ohm":1})
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc115-resonance-loop-vcf")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc115-resonance-loop-vcf"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 422",card)
        self.assertIn("100 pF",card)
        self.assertIn("2.2 kΩ",card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("three A100K",card)
        self.assertIn("864/864",card)
        self.assertIn("768/768",card)
        self.assertEqual(len(r["repo_evidence"]),17)
        self.assertIn("45 domain refusals",card)
        self.assertIn("44.65 V/V",card)
        for path in r["repo_evidence"]:
            self.assertTrue((ROOT/path).is_file(),path)
