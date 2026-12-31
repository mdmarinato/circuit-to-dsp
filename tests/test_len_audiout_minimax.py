import gzip
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_minimax import scales,ordinary,RATES,UPPER
ROOT=Path(__file__).resolve().parents[1]


class AudioutMinimaxTests(TestCase):
    def test_relative_and_absolute_scales_not_fit_to_response(self):
        for rate in RATES:
            c=scales(rate)["relative_minimax"]
            self.assertAlmostEqual(1-c,c*ordinary(UPPER,rate)/UPPER-1,places=12)
            self.assertLess(c,1.)

    def test_independent_actual_holdout_retains_lower_rate_refusals(self):
        r=json.loads(gzip.decompress((ROOT/"database/source-revision-audits/len-audiout-minimax-297.json.gz").read_bytes()))
        self.assertEqual(r["actual_terminal_AC_observations"],1280)
        expected=((784,896,808),(912,1024,1024),(1168,1088,1088),(1256,1280,1280))
        for rate,counts in zip(r["rates"],expected):
            a=[v for v in r["rows"] if v["rate"]==rate and v["active"]]
            i=[v for v in r["rows"] if v["rate"]==rate and not v["active"]]
            self.assertEqual((len(a),len(i)),(1280,1280))
            for name,count in zip(("ordinary","absolute_minimax","relative_minimax"),counts):
                self.assertEqual(sum(v[name]["pass"] for v in a),count)
                self.assertTrue(all(v[name]["pass"] for v in i))
        self.assertFalse(r["compiled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
