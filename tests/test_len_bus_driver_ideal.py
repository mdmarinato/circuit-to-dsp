import itertools
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_ideal import deck,expected,STATES,SOURCE_OHMS

ROOT=Path(__file__).resolve().parents[1]

class BusDriverIdealTests(TestCase):
    def test_explicit_ground_normal_and_independent_fixed_switch(self):
        opened=deck((True,False),False,0,1000)
        self.assertIn("Vnormal1 ingate 0 0",opened)
        self.assertNotIn("VSWCV",opened)
        self.assertIn("RL2 buscv 0 22000",opened)
        self.assertIn("EU2 raw2 0 incv cvbusbuffer 1e8",opened)
        closed=deck((True,False),True,0,1000)
        self.assertIn("VSWCV cvbusbuffer buscv 0",closed)
        self.assertIn("VSWGATE gatebusbuffer busgate 0",closed)
        self.assertGreater(expected((True,False),False,0,1000)[3],0)
        self.assertEqual(expected((True,False),False,0,1000)[6],0)
        self.assertGreater(expected((True,False),True,0,1000)[6],0)
        with self.assertRaises(ValueError):deck((True,True),True,0,750)

    def test_actual_independent_ideal_reference_and_wrong_feedback(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-ideal-246.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_probe_observations"],r["passed"]),(32,2688,32))
        self.assertEqual({(tuple(v["jack_patched"]),v["switch_closed"],v["driver"],v["source_ohm"]) for v in r["results"]},
                         set(itertools.product(STATES,(False,True),(0,1),SOURCE_OHMS)))
        self.assertLess(r["max_error_v"],2e-8)
        self.assertTrue(all(v["pass"] and v["bus_is_driven"]==v["switch_closed"] for v in r["results"]))
        self.assertTrue(all(v["refused"] and v["max_output_error_v"]>.005 for v in r["negative_controls"]))
        self.assertTrue(r["open_bus_voltage_is_ground_referenced_bench_load_only"])
        self.assertFalse(r["bus_interaction_qualified"])
        self.assertFalse(r["actual_TL074_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
