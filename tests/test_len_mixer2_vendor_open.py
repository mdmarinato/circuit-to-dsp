import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_vendor_open import vendor_deck,FRACTIONS
ROOT=Path(__file__).resolve().parents[1]
class Mixer2VendorOpenTests(TestCase):
    def test_exact_signal_macro_seams_and_detector_open(self):
        d=vendor_deck("MODEL",(True,)*6,False,FRACTIONS[0],0,12)
        self.assertIn("XA1 0 s1 vplus vminus gain1 TL074",d)
        self.assertIn("XB1 0 t1 vplus vminus raw1 TL074",d)
        self.assertIn("XA2 0 s2 vplus vminus gain2 TL074",d)
        self.assertIn("XB2 0 t2 vplus vminus raw2 TL074",d)
        self.assertIn("Vnormal norm1 out1 0",d)
        self.assertIn("Cdet1 det1 0 100n",d)
        self.assertNotIn("D3 raw1",d)

    def test_actual_finite_reverse_coupling_and_original_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-vendor-open-264.json").read_text())
        self.assertEqual(r["original_attempt"]["status"],"refused")
        self.assertTrue(any("MIF-ERROR" in x and "poly" in x for x in r["original_attempt"]["diagnostics"]))
        self.assertEqual((r["basis_cases"],r["AC_probe_observations"]),(768,32256))
        a=[v for v in r["results"] if v["active"]];i=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(a),sum(v["matches_ideal"] for v in a)),(1440,0))
        self.assertEqual((len(i),sum(v["matches_ideal"] for v in i)),(3168,2976))
        bad=[v for v in i if not v["matches_ideal"]]
        self.assertEqual(len(bad),192)
        self.assertTrue(all(not v["output1_patched"] and v["driver"]>=3 and v["port"] in ("raw1","out1") for v in bad))
        self.assertGreater(max(v["max_idle_v"] for v in bad),3.6e-6)
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
