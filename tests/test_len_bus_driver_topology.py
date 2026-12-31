import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_topology import EXPECTED,FOLLOWERS

ROOT=Path(__file__).resolve().parents[1]

class BusDriverTopologyTests(TestCase):
    def test_complete_ledger_matches_original_and_negative_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-topology-245.json").read_text())
        self.assertEqual({v["ref"]:(v["value"],v["contacts"]) for v in r["ledger"]},EXPECTED)
        self.assertEqual(sum(len(v["contacts"]) for v in r["ledger"]),84)
        self.assertEqual(r["mating_pin_pairs"],10)
        self.assertEqual(r["grounded_input_normals"],["J1","J3"])
        self.assertEqual(r["explicit_unconnected_output_normals"],["J2","J4"])
        self.assertEqual(r["switch_common_contacts"],["2","5"])
        self.assertEqual(r["switch_open_contacts"],["3","6"])
        self.assertEqual(r["bus_connector_unused_5v_pin"],"6")
        for path,name in zip(r["post_resistor_feedback"],FOLLOWERS):
            self.assertEqual((path["path"],path["resistor"],path["positive_pin"],path["negative_pin"],path["output_pin"]),name)
            self.assertEqual(path["resistance_ohm"],270)
        self.assertEqual({v["control"] for v in r["negative_controls"]},{"feedback_before_resistor","input_normal","bus_switch_bypass","mating_order","unused_5v"})
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
