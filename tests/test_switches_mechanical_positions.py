import json
from pathlib import Path
from unittest import TestCase
from scripts.check_switches_mechanical_positions import HOLES,GRAPHICS
ROOT=Path(__file__).resolve().parents[1]
class SwitchesMechanicalTests(TestCase):
    def test_exact_remaining_metadata_residual_no_waiver(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-mechanical-388.json").read_text())
        self.assertEqual({v["ref"] for v in r["classified_mechanical_positions"]},HOLES)
        self.assertEqual({v["ref"] for v in r["classified_board_only_graphics"]},GRAPHICS)
        for v in r["classified_mechanical_positions"]:
            self.assertTrue(v["nonplated"]);self.assertEqual(v["drill_mm"],3.2)
            self.assertEqual(v["schematic_value"],v["board_value"]);self.assertIsNone(v["pin"]);self.assertIsNone(v["net"])
        self.assertTrue(all(v["board_only"] and v["pads"]==0 for v in r["classified_board_only_graphics"]))
        self.assertTrue(r["electrical_partition_match"])
        self.assertFalse(r["original_comparator_declared_facts_match"]);self.assertFalse(r["general_waiver"])
        self.assertFalse(r["source_certified"]);self.assertEqual(r["physical_fidelity"],"not_run")
