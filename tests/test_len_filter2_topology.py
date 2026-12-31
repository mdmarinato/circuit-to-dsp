import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
class Filter2TopologyTests(TestCase):
    def test_literal_all_contacts_mechanical_and_mutation_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-topology-355.json").read_text())
        self.assertEqual(len(r["ledger"]),76);self.assertEqual(sum(len(v["contacts"]) for v in r["ledger"]),238)
        self.assertEqual(len(r["channels"]),2);self.assertEqual(r["mating_pin_pairs"],17)
        self.assertEqual(r["input_normal"],"J103.TN -> IN-1");self.assertEqual(r["switch_bridge_literal_note"],"Pins 3 & 5 must be connected")
        self.assertEqual(len(r["pinless_components"]),6)
        self.assertEqual([v["ref"] for v in r["selected_nonplated_mounting_pad_review"]],["H102","H104"])
        self.assertTrue(all(v["pad_type"]=="np_thru_hole" and v["net"] is None for v in r["selected_nonplated_mounting_pad_review"]))
        self.assertEqual(r["strict_hierarchy_refusal_retained"],"Missing or duplicate declared unit pins.")
        self.assertEqual(len(r["negative_controls"]),7);self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
