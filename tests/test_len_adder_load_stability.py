import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_load_stability import load_transfer

ROOT=Path(__file__).resolve().parents[1]

class AdderLoadStabilityTests(TestCase):
    def test_tiny_leading_coefficient_does_not_hide_positive_pole(self):
        z={"status":"fit","numerator":[.01,1e-12],"denominator":[1.]}
        identity=load_transfer(z,1000,1000)
        self.assertEqual(identity["status"],"identity")
        self.assertEqual(identity["denominator"],[1.])
        unstable=load_transfer(z,1000,2000)
        self.assertEqual(unstable["status"],"unstable")
        self.assertGreater(unstable["normalized_poles"][0][0],0)
        self.assertEqual(len(unstable["denominator"]),2)
        self.assertEqual(load_transfer(z,1000,500)["status"],"stable")
        with self.assertRaises(ValueError):load_transfer(z,1000,0)
        with self.assertRaises(ValueError):load_transfer({"status":"unstable"},1000,500)
    def test_actual_frequency_pass_is_not_a_stability_certificate(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-load-stability-216.json").read_text())
        self.assertEqual((r["cases"],r["stable_or_identity"],r["unstable_or_refused"]),(96,52,44))
        for order,stable,unstable in ((2,34,10),(3,10,34)):
            rows=[v for v in r["results"] if v["numerator_order"]==order]
            self.assertEqual(sum(v["correction"]["status"]=="stable" for v in rows),stable)
            self.assertEqual(sum(v["correction"]["status"]=="unstable" for v in rows),unstable)
            self.assertEqual(sum(v["correction"]["status"]=="identity" for v in rows),4)
        self.assertTrue(all(not v["eligible_for_discrete_study"] for v in r["results"] if v["correction"]["status"]=="unstable"))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
