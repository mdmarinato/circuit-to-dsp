"""Original BMC114 source registration must preserve its evidence boundary."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc114_intake import ROOT,HASHES,pinned
class BMC114IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc114-intake-1045.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0559ffcd8c039d49002cc697b4b311ec9c40cbab2736a800653d6c13957275ed")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["bands"],[-2,-1,0,1,2])
        self.assertEqual(r["bom_clipping_diodes"],{"1N60P":10,"1N4733":2})
        self.assertEqual((r["drawn_break_feed_ohm_12v"],r["author_bom_break_feed_ohm_15v"]),(200000,270000))
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc114-diode-break-shaper")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc114-diode-break-shaper"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 422",card)
        self.assertIn("270 kΩ",card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("TL062P",card)
        self.assertIn("TL072",card)
        self.assertIn("38/40",card)
        self.assertIn("40 unordered cases",card)
        self.assertIn("60/60",card)
        self.assertEqual(len(r["repo_evidence"]),17)
        self.assertIn("52.48",card)
        self.assertIn("80 independent mute mutant",card)
        for path in r["repo_evidence"]:
            self.assertTrue((ROOT/path).is_file(),path)
