import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class SwitchesTopologyTests(TestCase):
    def test_literal_four_channels_and_eight_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-topology-375.json").read_text())
        self.assertEqual(len(r["ledger"]),109)
        self.assertEqual(sum(len(v["contacts"]) for v in r["ledger"]),326)
        self.assertEqual([v["input_normal"] for v in r["channels"]],["GND","IN-1","IN-2","IN-3"])
        self.assertEqual({j for v in r["channels"] for j in v["JFETs"]},{"Q3","Q4","Q5","Q6","Q9","Q10","Q11","Q12"})
        self.assertEqual(r["mating_pin_pairs"],20)
        self.assertEqual(len(r["negative_controls"]),8)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
