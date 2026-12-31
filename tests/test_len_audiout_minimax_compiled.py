import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_audiout_minimax_compiled import sections,candidates,RATE,FRACTIONS,FIXTURES
from scripts.check_len_audiout_minimax import scales,ordinary
from scripts.check_len_mixer2_signal_fit import evaluate
ROOT=Path(__file__).resolve().parents[1]


class AudioutMinimaxCompiledTests(TestCase):
    def test_scaled_stable_frozen_sections_match_mapping(self):
        f=np.array([240.,2570.,13690.,19630.])
        z=np.exp(-2j*np.pi*f/RATE)
        for port in ("differential","common"):
            fit=candidates()[FRACTIONS[0],0,12,FIXTURES[1],"left",port]
            a=np.ones(len(f),complex)
            for b,d in sections(fit):
                self.assertTrue(np.all(abs(np.roots(d))<1))
                a*=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,d)
            np.testing.assert_allclose(a,evaluate(fit,scales(RATE)["relative_minimax"]*ordinary(f,RATE)),rtol=2e-4,atol=1e-12)

    def test_actual_selected_64x_capture_retains_failures(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-minimax-compiled-298.json").read_text())
        self.assertEqual(r["rate"],3072000)
        self.assertEqual(len(r["rows"]),48)
        a=[v for v in r["rows"] if v["active"]];i=[v for v in r["rows"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(24,24))
        for mode,expected in (("native_float",(19,21,6)),("wide_float_literals",(21,22,24)),("wide_decimal_literals",(24,24,24))):
            self.assertTrue(r["capture"][mode]["reset_exact"])
            self.assertEqual(sum(v[mode+"_nominal"]["pass"] for v in a),expected[0])
            self.assertEqual(sum(v[mode+"_mapped"]["pass"] for v in a),expected[1])
            self.assertEqual(sum(v[mode+"_mapped"]["pass"] for v in i),expected[2])
        self.assertFalse(r["real_resampling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
