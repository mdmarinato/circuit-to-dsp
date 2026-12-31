import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_output_fit import TRAIN,HOLDOUT,ORDERS,LIMITS,CASES
ROOT=Path(__file__).resolve().parents[1]
class Filter2OutputFitTests(TestCase):
    def test_disjoint_actual_fit_population_and_refused_orders(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-output-fit-361.json").read_text())
        self.assertFalse(set(TRAIN)&set(HOLDOUT));self.assertEqual(len(r["sources"]),24);self.assertEqual(len(r["rows"]),144)
        for order,passed in zip(ORDERS,(0,4,12,24,12,0)):
            rows=[v for v in r["rows"] if tuple(v["order"])==order]
            self.assertEqual(len(rows),24);self.assertEqual(sum(v["holdout_pass"] for v in rows),passed)
        selected=[v for v in r["rows"] if v["order"]==[5,6]]
        self.assertEqual({(v["channel"],v["mode"],v["frequency_resistance_fraction"],v["Q_resistance_fraction"]) for v in selected},set(CASES))
        self.assertTrue(all(v["fit"]["status"]=="fit" and v["holdout_pass"] and v["max_db"]<=LIMITS[0] and v["max_deg"]<=LIMITS[1] for v in selected))
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
