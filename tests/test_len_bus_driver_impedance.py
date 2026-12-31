import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_impedance import deck,expected_loaded

ROOT=Path(__file__).resolve().parents[1]

class BusDriverImpedanceTests(TestCase):
    def test_isolated_bench_injection_not_independent_signal_drive(self):
        d=deck((True,True),False,1000,12,"buscv")
        self.assertIn("Vinput0 s0 0 AC 0",d)
        self.assertIn("Vinput1 s1 0 AC 0",d)
        self.assertIn("Ibench 0 buscv AC ",d)
        self.assertNotIn("VSWCV",d)
        self.assertEqual(expected_loaded("buscv",False),22000)
        self.assertLess(expected_loaded("buscv",True),3e-6)
        with self.assertRaises(ValueError):deck((True,True),True,1000,12,"invented")

    def test_actual_ideal_and_translated_load_deembedding(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-impedance-252.json").read_text())
        self.assertEqual((r["cases_each_model"],r["AC_probe_observations_each_model"],len(r["results"])),(128,4096,512))
        self.assertTrue(all(v["ideal_pass"] for v in r["results"]))
        a=[v for v in r["results"] if v["open_terminal"]];b=[v for v in r["results"] if not v["open_terminal"]]
        self.assertEqual((len(a),len(b)),(128,384))
        self.assertTrue(all(v["deembedded_output_ohm"] is None and v["translated_open_isolation_v"]==0 for v in a))
        self.assertLess(max(v["translated_open_load_error_ohm"] for v in a),3e-11)
        z=[abs(complex(*v["deembedded_output_ohm"])) for v in b]
        self.assertGreater(min(z),.0034);self.assertLess(max(z),4.88)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["bus_interaction_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
