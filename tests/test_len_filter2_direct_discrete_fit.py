import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_direct_discrete_fit import RATES,ORDERS
ROOT=Path(__file__).resolve().parents[1]
class Filter2DirectDiscreteFitTests(TestCase):
    def test_actual_nominal_training_holdout_gate_preserves_all_failures(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-direct-discrete-fit-365.json").read_text())
        self.assertEqual(len(r["rows"]),576)
        for rate in RATES:
            for order in ORDERS:
                rows=[v for v in r["rows"] if v["rate_hz"]==rate and tuple(v["order"])==order]
                self.assertEqual(len(rows),24)
                self.assertEqual(sum(v["two_holdouts_pass"] for v in rows),4 if rate==384000 and order in ((4,5),(5,6)) else 0)
        selected=[v for v in r["rows"] if v["two_holdouts_pass"] and v["order"]==[5,6]]
        self.assertEqual({(v["channel"],v["mode"],v["frequency_resistance_fraction"],v["Q_resistance_fraction"]) for v in selected},
                         {(1,"lp",.8,.2),(1,"lp",.8,.8),(2,"lp",.8,.2),(2,"lp",.8,.8)})
        self.assertFalse(r["compiled_DSP_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
