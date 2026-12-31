"""Review actual high-rate direct compiled state evidence, not a resampling claim."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_native import ROOT, CASES, TONES, selected, source, harness, SETTLE_SECONDS, WINDOW_SECONDS
from scripts.check_len_filter2_output_fit import LIMITS
from scripts.check_len_filter2_direct_causal import IDLE


class Filter2HighRateNativeTests(TestCase):
    def test_actual_direct_selected_profiles_all_observed(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-native-428.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "f171cb4eba3ce920af9ce0f6a0afea457bb14f9b49a17e25d09a7bf52a96c0db")
        r=json.loads(raw)
        self.assertEqual(r["scope"],"actual_direct_high_rate_native_delta_numerator_no_resampling")
        self.assertFalse(r["actual_resampling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual(len(r["hosts"]),3)
        self.assertEqual(len(r["observations"]),24)
        self.assertEqual(r["tones_hz"],[list(fs) for fs in TONES])
        fits=selected()
        for host,(mode,rate) in zip(r["hosts"], CASES):
            self.assertEqual((host["mode"],host["rate_hz"]),(mode,rate))
            self.assertTrue(host["repeat_exact"])
            self.assertEqual(host["settle_samples"],rate*SETTLE_SECONDS)
            self.assertEqual(host["window_samples"],int(rate*WINDOW_SECONDS))
            self.assertEqual(host["identity"]["source_sha256"],sha256(source(fits,mode,rate).encode()).hexdigest())
            self.assertEqual(host["identity"]["harness_sha256"],sha256(harness(rate).encode()).hexdigest())
            group=[v for v in r["observations"] if v["mode"]==mode]
            self.assertEqual(sum(v["active"] for v in group),4)
            self.assertEqual(sum(not v["active"] for v in group),4)
            for v in group:
                self.assertTrue(v["pass"])
                if v["active"]:
                    self.assertLessEqual(v["db"],LIMITS[0])
                    self.assertLessEqual(v["deg"],LIMITS[1])
                else:
                    self.assertLessEqual(v["idle_v"],IDLE)
