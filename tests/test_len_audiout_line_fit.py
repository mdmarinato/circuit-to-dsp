import collections
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_audiout_line_fit import TRAIN,HOLDOUT
ROOT=Path(__file__).resolve().parents[1]


class AudioutLineFitTests(TestCase):
    def test_disjoint_terminal_and_common_mode_fit_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-line-fit-288.json").read_text())
        self.assertEqual(r["training_hz"],list(TRAIN))
        self.assertEqual(r["holdout_hz"],list(HOLDOUT))
        self.assertFalse(set(TRAIN)&set(HOLDOUT))
        self.assertEqual((r["basis_cases"],r["actual_terminal_AC_observations"]),(32,2944))
        self.assertEqual(len(r["source"]),128)
        self.assertEqual(len(r["idle"]),128)
        self.assertTrue(all(v["pass"] for v in r["idle"]))
        for order,count in zip(r["orders"],(0,0,0,104,126,5)):
            a=[v for v in r["results"] if v["order"]==order]
            self.assertEqual(len(a),128)
            self.assertEqual(sum(v["holdout_pass"] for v in a),count)
        self.assertEqual(collections.Counter(v["port"] for v in r["results"] if v["order"]==[3,4] and v["holdout_pass"]),
                         {"positive":32,"negative":32,"differential":32,"common":8})
        self.assertEqual(collections.Counter(v["port"] for v in r["results"] if v["order"]==[4,5] and v["holdout_pass"]),
                         {"positive":30,"negative":32,"differential":32,"common":32})
        self.assertFalse(r["refitted"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
