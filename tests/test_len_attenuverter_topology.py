import json
from pathlib import Path
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterTopologyTests(TestCase):
    def test_actual_full_contact_ledger_and_normal_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-topology-229.json").read_text())
        self.assertEqual(len(r["ledger"]),47)
        self.assertEqual(sum(len(v["contacts"]) for v in r["ledger"]),160)
        self.assertEqual(r["mating_pin_pairs"],18)
        m=r["reviewed_normal_pot_reference_contacts"]
        self.assertEqual(m["J1"]["TN"],"+5VREF")
        self.assertEqual(m["J3"]["TN"],"IN-1")
        self.assertEqual(m["J2"]["TN"],"OUT-1-NORMAL")
        self.assertEqual(m["J4"]["TN"],"unconnected-(J4-PadTN)")
        self.assertEqual(m["RV2"],{"1":"+5VREF","2":"OFFSET-1","3":"-5VREF"})
        self.assertEqual({v["control"] for v in r["negative_controls"] if v["refused"]},{"input_normal","offset_wiper","mating_pair"})
        self.assertFalse(r["reference_behavior_qualified"])
        self.assertFalse(r["jack_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
