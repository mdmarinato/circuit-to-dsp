"""Original PWM envelope source and absent firmware remain distinct."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc042_intake import ROOT,HASHES,pinned

class BMC042IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-intake-869.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6d689c4696649af0b1097740c4dd9ad9286459cfe61d6eedad011d3bbb0fd161")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_numbered_MCU_roles"]["5"],"PWM output")
        self.assertEqual(r["capacitor_population_discrepancy"],{"schematic_0_01uF":5,"BOM_0_01uF":3,"actual_fitted":None})
        self.assertFalse(r["firmware_source_or_binary_in_registered_assets"])
        self.assertFalse(r["PWM_frequency_and_firmware_behavior_measured"])
        self.assertEqual(r["author_pdf"]["/circuit-graph"]["http"],422)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc042-single-ar")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"] if "bartonmusicalcircuits.com" in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc042-single-ar"',1)[1].split("</details>",1)[0]
        self.assertIn("firmware",card)
        self.assertIn("HTTP 422",card)
        self.assertIn("525/525",card)
        self.assertIn("24 above nominal",card)
        self.assertNotIn('class="scoped-reference"',card)
