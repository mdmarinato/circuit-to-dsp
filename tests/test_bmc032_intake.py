"""Original bandpass blend feedback and source scope."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc032_intake import ROOT,HASHES,pinned

class BMC032IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-intake-859.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"469c6919ef0de8df76b0e620e7895c56c5b4b7a717eb6c73ac91ca45ffdff546")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_blend_feedback_ohm"],220000)
        self.assertEqual(r["prose_nominal_output_gain"],2)
        self.assertEqual(r["drawing_unloaded_virtual_ground_inverting_gain_term"],2.2)
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["native_pin_graph_or_actual_rails_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc032-blended-bandpass")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc032-blended-bandpass"',1)[1].split("</details>",1)[0]
        self.assertIn("220 kΩ",card)
        self.assertIn("HTTP 422",card)
        self.assertIn("864/864",card)
        self.assertIn("49,152",card)
        self.assertNotIn('class="scoped-reference"',card)
