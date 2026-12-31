import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_causal_wide_host import FREQS,FIT,PRIOR_FREQS,MODES
ROOT=Path(__file__).resolve().parents[1]
RECEIPTS=ROOT/"database/source-revision-audits"


class Mixer2CausalWideHostTests(TestCase):
    def test_exact_new_grid_and_control_boundary(self):
        p=json.loads(FIT.read_text())
        self.assertEqual(set(FREQS)&(set(PRIOR_FREQS)|set(p["training_hz"])|set(p["holdout_hz"])|set(p["independent_hz"])),{20000})
        self.assertEqual(len(FREQS),9)

    def test_actual_causal_host_all_policies_absolute_and_wire_relative(self):
        r=json.loads((RECEIPTS/"len-mixer2-causal-wide-host-278.json").read_text())
        self.assertEqual((r["base_rate"],r["factor"],r["internal_rate"]),(48000,8,384000))
        self.assertEqual(r["prior_grid_control_hz"],[20000])
        self.assertEqual(len(r["hosts"]),8)
        self.assertEqual(len(r["observations"]),864)
        self.assertEqual(sum(v["active"] for v in r["observations"]),648)
        for h in r["hosts"]:
            for name in ("wide_float_literals","wide_decimal_literals"):
                for mode in MODES:
                    v=h["statistics"][name][mode]
                    self.assertEqual(v["wire_delay_samples"],64)
                    self.assertTrue(v["reset_exact"])
                    self.assertLess(v["wire_oracle_peak_v"],2.3e-8)
        for v in r["observations"]:
            for name in ("wide_float_literals","wide_decimal_literals"):
                for mode in MODES:
                    for criterion in ("absolute","wire_relative"):
                        self.assertTrue(v[f"{name}_{mode}_{criterion}"]["pass"])
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
