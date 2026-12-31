"""Actual macro observations include the ideal-short capacitive load refusal."""
from hashlib import sha256
import json
from collections import Counter
from unittest import TestCase
from scripts.check_len_noise_sh_tl074_slew import ROOT,TL074_SHA,deck

class LenNoiseSHActualSlewTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-tl074-slew-542.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1e6af20dc92718acecd0a769f70009e8540d4733ed70bde256efc0659b835a2d")
        r=json.loads(raw);self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual((r["observations"],r["passes"]),(576,530))
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(r["literal_U4_supply_names"],{"11":["-12V"],"4":["+12V","RV-CLOCK-FREQ-1"]})
        fail=[x for x in r["rows"]if not x["pass"]]
        self.assertEqual(Counter(x["frequency_hz"]for x in fail),{20000:18,60000:28})
        self.assertEqual(Counter(x["fixed_resistance_ohm"]for x in fail),{0:36,10000:6,100000:2,1000000:2})
        self.assertGreater(max(x["error_db"]for x in r["rows"]),35)
        for flag in ("exact_packaged_TL074BCN_qualified","physical_angle_mapping_qualified","actual_JFET_sample_hold_qualified","external_mating_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_exact_short_distinct_from_finite_resistance(self):
        self.assertIn("Vshort holdbuf slew 0",deck("MODEL",0,100000,12))
        self.assertIn("Rpot holdbuf slew 10000",deck("MODEL",10000,100000,12))
        self.assertNotIn("Vshort",deck("MODEL",10000,100000,12))
