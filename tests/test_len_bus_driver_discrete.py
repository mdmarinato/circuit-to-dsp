import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_bus_driver_discrete import joint_source,qualified_fits

ROOT=Path(__file__).resolve().parents[1]

class BusDriverDiscreteTests(TestCase):
    def test_explicit_independent_state_and_terminal_routing(self):
        f=qualified_fits()
        opened=joint_source(f,12,(True,False),False,1000,384000)
        closed=joint_source(f,12,(True,False),True,1000,384000)
        self.assertIn("val x1 = 0.0;",opened)
        self.assertIn("return (y0, y1, y2, y3, 0.0, 0.0);",opened)
        self.assertIn("return (y0, y1, y2, y3, y1, y3);",closed)
        self.assertEqual(opened.count("mem "),8)
        with self.assertRaises(ValueError):joint_source(f,12,(True,True),True,1000,96000)

    def test_actual_nominal_mapped_population_and_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-discrete-250.json").read_text())
        self.assertEqual(len(r["implementation"]),64)
        self.assertEqual(len(r["results"]),3072)
        self.assertTrue(all(v["exact_terminal_alias_or_open_zero"] for v in r["implementation"]))
        for rate,kind,n,passed,outside in ((48000,"nominal",2688,2528,0),(48000,"mapped",2304,2304,384),
                                         (384000,"nominal",2688,2688,0),(384000,"mapped",2688,2688,0)):
            for platform in ("JS","native"):
                a=[v for v in r["results"] if (v["rate"],v["comparison"],v["implementation"])==(rate,kind,platform)]
                self.assertEqual(sum(v["observed"] for v in a),n)
                self.assertEqual(sum(v["passed"] for v in a),passed)
                self.assertEqual(sum(len(v["outside_coverage_nominal_hz"]) for v in a),outside)
                self.assertEqual(sum(len(v["refusals"]) for v in a),n-passed)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
