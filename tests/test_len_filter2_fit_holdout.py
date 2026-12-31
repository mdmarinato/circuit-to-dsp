import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_fit_holdout import FREQS,TRAIN,HOLDOUT,CASES,key,FIT_SHA,selected
ROOT=Path(__file__).resolve().parents[1]
class Filter2FitHoldoutTests(TestCase):
    def test_frozen_selected_order_and_new_actual_holdout(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-fit-holdout-362.json").read_text())
        self.assertEqual(r["fit_receipt_sha256"],FIT_SHA);self.assertEqual(len(selected()),24)
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))
        self.assertEqual({key(v) for v in r["rows"]},set(CASES));self.assertEqual(len(r["rows"]),24)
        self.assertTrue(all(v["pass"] and v["max_db"]<=.001 and v["max_deg"]<=.05 for v in r["rows"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
