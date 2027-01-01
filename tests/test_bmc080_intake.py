"""Original diode ladder and rail-bypass conflict must not silently promote hardware."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.check_bmc080_intake import ROOT,HASHES,pinned


class BMC080IntakeTests(TestCase):
    def test_receipt_and_refusals(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"eacc80c624d06c63cdc3652579d7ebcca868925e9df9b66cf7a8073485ee3ec1")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["visible_diode_count"],r["diodes_per_column"],r["visible_diode_columns"]),(14,7,2))
        self.assertEqual(r["visible_ladder_cross_caps_f"],[.1e-6]*4)
        self.assertEqual(r["rail_bypass_source_conflict"],{"schematic_f_each":.1e-6,"prose_and_BOM_f_each":.01e-6,"actual_fitted_value":None})
        self.assertTrue(r["15v_build_untested_by_author"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["status"],"needs_review")
        self.assertFalse(r["native_pin_net_export_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as t:
            with self.assertRaises(ValueError):pinned(t)

    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc080-diode-ladder-low-pass")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc080-diode-ladder-low-pass"',1)[1].split("</details>",1)[0]
        self.assertIn("0.01 µF",card)
        self.assertIn("fitted values unknown",card)
        self.assertNotIn('class="scoped-reference"',card)
