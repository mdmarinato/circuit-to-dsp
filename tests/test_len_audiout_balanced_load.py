import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_balanced_load import FIXTURES,spectral_metrics
ROOT=Path(__file__).resolve().parents[1]


class AudioutBalancedLoadTests(TestCase):
    def test_common_mode_and_differential_are_distinct(self):
        v=spectral_metrics((1.01,-.99),(1.,-1.))
        self.assertAlmostEqual(v["differential_gain_error_db"],0.)
        self.assertAlmostEqual(v["common_v"],.01)
        self.assertAlmostEqual(v["ideal_common_v"],0.)

    def test_actual_finite_balanced_common_mode_retained(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-balanced-load-287.json").read_text())
        self.assertEqual((r["basis_cases_per_variant"],r["AC_probe_observations_per_variant"]),(32,896))
        self.assertEqual(len(r["rows"]),448)
        self.assertEqual([tuple(v) for v in r["fixtures_ohm"]],list(FIXTURES))
        for f in FIXTURES:
            a=[v for v in r["rows"] if v["active"] and tuple(v["load_fixture_ohm"])==f]
            i=[v for v in r["rows"] if not v["active"] and tuple(v["load_fixture_ohm"])==f]
            self.assertEqual((len(a),len(i)),(56,56))
            self.assertGreater(max(v["common_v"] for v in a),.0007)
            self.assertGreater(max(v["differential_phase_error_deg"] for v in a),1.)
            self.assertTrue(all(v["idle_common_v"]==0. and v["idle_diff_v"]==0. for v in i))
        self.assertFalse(r["actual_lm4808_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
