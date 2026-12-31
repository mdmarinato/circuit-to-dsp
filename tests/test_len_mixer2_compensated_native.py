import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_compensated_native import compensated_source
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates, RATE
from scripts.check_len_mixer2_discrete import joint_source
from scripts.check_len_mixer2_vendor_open import FRACTIONS

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "database/source-revision-audits"


class Mixer2CompensatedNativeTests(TestCase):
    def test_compensation_only_changes_three_reverse_paths_per_normal_config(self):
        fits = qualified_candidates()
        for rail in (12, 15):
            for q in FRACTIONS:
                ordinary = joint_source(fits, rail, q, True, RATE)
                self.assertEqual(compensated_source(fits, rail, q, True), ordinary)
                source = compensated_source(fits, rail, q, False)
                self.assertEqual(source.count("fun reverse"), 3)
                self.assertEqual(source.count("mem dalo0;"), 3)

    def test_actual_binary32_compensation_is_refused_without_erasing_original(self):
        r = json.loads((RECEIPTS / "len-mixer2-compensated-native-273.json").read_text())
        baseline = json.loads((RECEIPTS / "len-mixer2-native-precision-272.json").read_text())
        self.assertEqual(len(r["hosts"]), 8)
        self.assertTrue(all(x["unchanged_paths_exact"] for x in r["hosts"]))
        self.assertEqual(len(r["observations"]), 672)
        self.assertTrue(all(v["JS"]["pass"] for v in r["observations"]))
        self.assertTrue(all(v["native"]["pass"] for v in r["observations"] if not v["active"]))
        bad = [v for v in r["observations"] if not v["native"]["pass"]]
        self.assertEqual(len(bad), 19)
        self.assertTrue(all(v["driver"] >= 3 and v["port"] == "out1" and not v["output1_patched"] for v in bad))
        gains, losses = 0, 0
        for a, b in zip(baseline["observations"], r["observations"]):
            for key in ("rail_v", "pot_resistance_fractions", "output1_patched", "driver", "port", "active", "hz"):
                self.assertEqual(a[key], b[key])
            gains += not a["native_float"]["pass"] and b["native"]["pass"]
            losses += a["native_float"]["pass"] and not b["native"]["pass"]
        self.assertEqual((gains, losses), (5, 13))
        self.assertFalse(r["refit"])
        self.assertFalse(r["causal_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
