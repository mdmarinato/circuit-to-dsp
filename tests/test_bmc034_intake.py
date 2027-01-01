"""Preserve three distinct document identities and linked version-one warning."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc034_intake import ROOT,HASHES,pinned
class BMC034IntakeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-intake-959.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"dc90c774dbd0e6124a2b29b2e6942a4811f682106278e6849de63b0e8439546f")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertTrue(r["linked_version1_ground_jumper_warning"])
        self.assertIsNone(r["actual_first_board_ground_jumper_population"])
        self.assertEqual((r["version1_clock_normal_series_ohm"],r["version1_1_clock_normal_series_ohm"]),(0,47000))
        self.assertEqual((r["version1_freq_sum_ohm"],r["version1_1_freq_sum_ohm"]),(100000,180000))
        self.assertEqual(r["comparator_drawings"]["version1_1"],{"12":"CT","13":"threshold"})
        self.assertTrue(r["version1_1_crossing_no_junction_visible"])
        self.assertEqual((r["version1_filter_cap_BOM_f"],r["version1_filter_cap_drawing_f"]),(20e-9,22e-9))
        self.assertTrue(all(v["/circuit-graph"]["http"]==422 and v["/convert"]["http"]==422 for v in r["author_pdf"].values()))
        self.assertFalse(r["unshown_second_filter_exact_pin_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc034-switched-resistor-vcf")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]if "bartonmusicalcircuits.com"in a["url"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc034-switched-resistor-vcf"',1)[1].split("</details>",1)[0]
        self.assertIn("ground",card);self.assertIn("47 kΩ",card);self.assertIn("HTTP 422",card)
        self.assertIn('139 visible',card)
        self.assertIn('four rail refusals',card)
        self.assertIn('AC432/432',card)
        self.assertIn('midcycle negative control refused',card)
        self.assertIn('DG202B',card)
        self.assertEqual(len(r['repo_evidence']),10)
        self.assertEqual(len(r['assets']),6)
        self.assertNotIn('class="scoped-reference"',card)
