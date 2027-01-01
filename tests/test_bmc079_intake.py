"""Separate nominal source and author-documented rail variants."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc079_intake import ROOT,HASHES,pinned


class BMC079IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["visible_supply_rails_v"],[-12,12])
        self.assertEqual(r["visible_gate_divider_ohm"],[2700,2200])
        self.assertEqual(r["documented_15v_variant"],{"gate_series_ohm":3300,"optional_threshold_rail_resistor_ohm":[1200000,1500000]})
        self.assertEqual(r["visible_threshold_rail_resistors_ohm"],[1000000,1000000])
        self.assertEqual(r["visible_time_cap_f"],.1e-6)
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=2"]["status"],"needs_review")
        self.assertFalse(r["actual_dual_gang_taper_and_matching_qualified"])
        self.assertFalse(r["native_pin_net_export_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as temp:
            with self.assertRaises(ValueError):pinned(temp)

    def test_catalog_boundary(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc079-rise-fall-detector")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()) | {"c20622bd9f4eb6e5fd2277ecab9810b7979574e194b10393807db964369960ef"})
        self.assertIn("3.3 kΩ",r["observed"])
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc079-rise-fall-detector"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        for evidence in ("bmc079-threshold-offsets-749.json","bmc079-time-response-750.json","bmc079-gate-divider-751.json","bmc079-stay-candidate-752.json","bmc079-direction-candidate-753.json","bmc079-visible-connectivity-755.json","bmc079-rail-filters-756.json"):
            self.assertIn(evidence,card)
        for boundary in ("4 bias-related node refusals","72 equality refusals","None establishes actual diode switching","99 terminal incidences","MOTM numbering and native PCB/ground continuity unverified"):
            self.assertIn(boundary,card)
