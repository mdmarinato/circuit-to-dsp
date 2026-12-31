import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_filter2_discrete import RATES,FREQS
ROOT=Path(__file__).resolve().parents[1]
class Filter2DiscreteTests(TestCase):
    def test_mathematical_mapping_nominal_refusals_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-discrete-363.json").read_text())
        self.assertEqual(len(r["rows"]),72);self.assertEqual(tuple(r["rates_hz"]),RATES)
        for rate,nominal in zip(RATES,(0,0,4)):
            rows=[v for v in r["rows"] if v["rate_hz"]==rate]
            self.assertEqual(len(rows),24);self.assertTrue(all(v["mapped_pass"] for v in rows))
            self.assertEqual(sum(v["nominal_actual"]["pass"] for v in rows),nominal)
            for v in rows:
                self.assertEqual(len(v["sections"]),3)
                for sec in v["sections"]:self.assertTrue(np.all(abs(np.roots(sec[3:]))<1))
        self.assertFalse(r["compiled_DSP_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
