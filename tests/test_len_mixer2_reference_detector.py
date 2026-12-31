import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_reference_detector import interpolate,solve,validate_graph

ROOT=Path(__file__).resolve().parents[1]

class Mixer2ReferenceDetectorTests(TestCase):
    def test_graph_equation_stays_strictly_bounded(self):
        graph=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]
        validate_graph(graph)
        for k in ("lower","typical","upper"):
            self.assertLess(solve(graph,4.,k)["kvl_error_v"],1e-12)
            self.assertIsNone(solve(graph,0.,k))
            self.assertIsNone(solve(graph,11.,k))
        with self.assertRaises(ValueError):interpolate(graph,1e-8,"typical")

    def test_actual_unloaded_divider_and_low_reference_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-reference-detector-263.json").read_text())
        self.assertEqual(len(r["divider"]),2)
        for row in r["divider"]:
            self.assertTrue(row["pass_divider"])
            self.assertLess(row["max_node_error_v"],1e-14)
            c={v["reference"]:v for v in row["reference_crossing_equations"]}
            self.assertEqual(c["vreflo"]["status"],"outside_graph")
            self.assertNotIn("raw_voltage_interval_v",c["vreflo"])
            self.assertEqual(c["vref4"]["status"],"bounded_graph_equation")
            self.assertEqual(c["vref5"]["status"],"bounded_graph_equation")
        self.assertEqual(sum(v["status"]=="outside_graph" for v in r["detector"]),4)
        self.assertFalse(r["actual_comparator_threshold_qualified"])
        self.assertFalse(r["actual_indicator_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
