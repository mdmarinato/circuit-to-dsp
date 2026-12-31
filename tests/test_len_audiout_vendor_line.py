import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_vendor_line import TL072_SHA,TL074_SHA
ROOT=Path(__file__).resolve().parents[1]


class AudioutVendorLineTests(TestCase):
    def test_original_refusal_and_finite_line_difference(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-vendor-line-286.json").read_text())
        self.assertEqual(r["TL072_SHA"],TL072_SHA)
        self.assertEqual(r["TL074_SHA"],TL074_SHA)
        self.assertEqual(r["original_attempt"]["status"],"refused")
        self.assertTrue(any("POLY" in v.upper() for v in r["original_attempt"]["diagnostics"]))
        self.assertEqual((r["basis_cases"],r["AC_probe_observations"]),(64,5376))
        a=[v for v in r["results"] if v["active"]];i=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(240,528))
        self.assertEqual(sum(v["matches_ideal"] for v in a),40)
        self.assertTrue(all(v["matches_ideal"] for v in i))
        self.assertTrue(all(v["port"] in ("inl","inr") for v in a if v["matches_ideal"]))
        self.assertNotIn("phonel",r["probes"])
        self.assertFalse(r["actual_lm4808_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
