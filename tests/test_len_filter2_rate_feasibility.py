import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_rate_feasibility import RATES,scale
ROOT=Path(__file__).resolve().parents[1]
class Filter2RateFeasibilityTests(TestCase):
    def test_mathematical_nominal_passes_and_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-rate-feasibility-364.json").read_text())
        self.assertEqual(tuple(r["rates_hz"]),RATES);self.assertEqual(len(r["rows"]),120)
        for rate,ordinary,relative in zip(RATES,(4,4,8,8,24),(0,0,0,12,24)):
            a=[v for v in r["rows"] if v["internal_rate_hz"]==rate]
            self.assertEqual(sum(v["ordinary"]["pass"] for v in a),ordinary)
            self.assertEqual(sum(v["relative_minimax"]["pass"] for v in a),relative)
            self.assertTrue(0<scale(rate)<=1)
        self.assertFalse(r["actual_resampling_qualified"]);self.assertFalse(r["compiled_DSP_qualified"])
