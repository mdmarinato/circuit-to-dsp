"""Candidate fixture metadata cannot become a capsule DC resistance."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc101_capsule_listing import ROOT,MODEL,MANUFACTURER_SHA,manufacturer

class BMC101CapsuleListingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-capsule-listing-901.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"dce18fa0915658fdc954bea352a59f6e44b95d3f2350b76427db7fe43fb02cc4")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_sha256"],MANUFACTURER_SHA)
        self.assertEqual(r["manufacturer_model"],MODEL)
        self.assertEqual(r["manufacturer_test_load_resistance_ohm"],1500)
        self.assertGreater(r["conditional_circuit_thevenin_r_ohm"],57000)
        self.assertTrue(r["manufacturer_table_does_not_define_capsule_DC_resistance"])
        self.assertFalse(r["fixture_matches_circuit"])
        self.assertFalse(r["full_datasheet_bytes_pinned"])
        self.assertFalse(r["actual_fitted_capsule_confirmed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            path=Path(td)/"mock.html";path.write_text("<table></table>")
            with self.assertRaises(ValueError):manufacturer(path)
