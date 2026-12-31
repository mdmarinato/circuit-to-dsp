"""Incremental capacitive feedthrough is not actual hold-time qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_noise_sh_j309_hold import ROOT,charge,independent,deck

class LenNoiseSHHoldTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-j309-hold-545.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fc0e4c5a97e3963a2928062305d3857442ef9619f12cbb7a2499a32c9cbe8042")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(36,36))
        self.assertTrue(r["independent_baseline_is_observed_after_gate_release"])
        self.assertLess(max(x["absolute_error_V"]for x in r["rows"]),3.1e-9)
        self.assertGreater(r["zero_gate_capacitance_negative_delta_V"],4e-5)
        self.assertEqual(len(r["actual_release_observations_not_independently_qualified"]),6)
        for flag in ("actual_gate_driver_qualified","actual_downstream_loading_and_leakage_qualified","physical_hold_time_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_charge_increment_and_zero_control(self):
        p={"CGD":"7p","CGS":"7p","PB":"3.37"}
        self.assertAlmostEqual(independent(-.0025,-5,-5,p),-.0025,places=12)
        self.assertGreater(independent(-.0025,-5,-4.9,p),-.0025)
        self.assertLess(independent(-.0025,-5,-5.1,p),-.0025)
        with self.assertRaisesRegex(ValueError,"reverse-biased"):charge(-1,p)
        self.assertEqual(deck("J",p,.1).replace("CGD=7p CGS=7p","CGD=0 CGS=0"),deck("J",p,.1,True))
