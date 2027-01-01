"""Register original BMC116 without inventing its firmware."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc116_intake import ROOT,HASHES,pinned
class BMC116IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc116-intake-1080.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"695c4d96f12ebc8c518890760638e766099e8ed149e608b86b0a8a4372c9aa7e")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_gate_divider_ohm"],[220000,100000])
        self.assertAlmostEqual(r["ideal_no_drop_11v_gate_upper_bound_v"],3.4375)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["http"],422)
        self.assertFalse(r["original_firmware_link_found_in_provided_source"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc116-vc-burst-generator")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc116-vc-burst-generator"',1)[1].split("</details>",1)[0]
        self.assertIn("HTTP 422",card)
        self.assertIn("3.4375 V",card)
        self.assertIn("firmware",card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("TL064P",card)
        self.assertIn("TL074",card)
        self.assertIn("24 absolute-voltage",card)
        self.assertEqual(len(r["repo_evidence"]),18)
        self.assertIn("200 ms",card)
        self.assertIn("11/12",card)
        for path in r["repo_evidence"]:
            self.assertTrue((ROOT/path).is_file(),path)
