"""Verify all forced source graph points, not a nonlinear device model."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc103_silicon_loadline import ROOT, LOADS, INTAKE, GRAPH, reference, forced_input


class BMC103SiliconLoadlineTest(TestCase):
    def test_exact_graph_receipt_and_matrix(self):
        raw = (ROOT / "database/source-revision-audits/bmc103-silicon-loadline-701.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "51871772244bcfeba21efca380d67b747875273b5f5ad43de8e77d4395b7ad6e")
        r = json.loads(raw)
        self.assertEqual((r["intake_sha256"], r["graph_receipt_sha256"]), (INTAKE, GRAPH))
        g = json.loads((ROOT / "database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())
        graph = g["diode_family_typical_low_current_graph"]
        self.assertEqual(r["passes"], 72)
        self.assertEqual(r["current_domain_a"], [graph[0]["current_a"], graph[-1]["current_a"]])
        self.assertEqual({(x["cell"], x["sign"], x["load_ohm"], x["graph"]["current_a"]) for x in r["rows"]},
                         set(itertools.product(("hard", "soft"), (-1, 1), LOADS,
                                               [row["current_a"] for row in graph])))
        for row in r["rows"]:
            point = row["graph"]
            self.assertIn(point, graph)
            i, vf = point["current_a"], point["typical_forward_v"]
            wanted = reference(row["cell"], row["sign"], i, vf, row["load_ohm"])
            self.assertEqual(row["expected"], wanted)
            self.assertEqual(row["imposed_input_v"], forced_input(row["cell"], row["sign"], i, vf))
            self.assertLessEqual(max(abs(a-b) for a,b in zip(row["actual"], wanted)), r["tolerance"])
        for err in r["wrong_resistor_errors"].values():
            self.assertGreater(err, r["tolerance"])
        self.assertFalse(r["actual_diode_manufacturer_and_model_qualified"])
        self.assertFalse(r["nonlinear_curve_or_reverse_current_qualified"])
        self.assertFalse(r["LED_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
