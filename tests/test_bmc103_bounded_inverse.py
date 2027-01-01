"""Input-driven interpolation never silently extrapolates."""
import json
import math
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc103_bounded_inverse import ROOT, PRIOR, GRAPH, solve_bounded, knots


class BMC103BoundedInverseTest(TestCase):
    def graph(self):
        return json.loads((ROOT / "database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())["diode_family_typical_low_current_graph"]

    def test_receipt_and_refusals(self):
        raw = (ROOT / "database/source-revision-audits/bmc103-bounded-inverse-706.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ec52703dc37d861d2037d181fd89471f63856c867d0f75c985d068e39b216a5b")
        r = json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"], r["graph_receipt_sha256"]), (PRIOR, GRAPH))
        self.assertEqual((r["interpolated"], r["numeric_passes"], r["below_domain_refused"],
                          r["above_domain_refused"]), (96, 96, 24, 20))
        graph = self.graph()
        for row in r["rows"]:
            wanted = solve_bounded(row["cell"], row["stimulus_v"], graph, row["load_ohm"])
            self.assertEqual(row["status"], wanted["status"])
            if row["status"] == "interpolated_conditional":
                self.assertEqual(row["expected"], wanted["expected"])
                self.assertTrue(row["numeric_pass"])
                self.assertTrue(row["within_selected_current_segment"])
            else:
                self.assertNotIn("actual", row)
                self.assertNotIn("expected", row)
        self.assertTrue(all(v > .02 for v in r["mutant_voltage_errors_v"].values()))
        self.assertFalse(r["full_waveform_cross_zero_qualified"])
        self.assertFalse(r["actual_diode_model_qualified"])
        self.assertFalse(r["LED_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_endpoint_sign_and_unsupported_center(self):
        g = self.graph()
        for cell in ("hard", "soft"):
            low, high = knots(cell, g)[0], knots(cell, g)[-1]
            for edge in (low, high):
                self.assertEqual(solve_bounded(cell, edge, g, 100000.)["status"], "interpolated_conditional")
            self.assertEqual(solve_bounded(cell, math.nextafter(low, 0), g, 100000.)["status"], "refused_below_typical_graph")
            self.assertEqual(solve_bounded(cell, math.nextafter(high, math.inf), g, 100000.)["status"], "refused_above_typical_graph")
            self.assertEqual(solve_bounded(cell, 0., g, 100000.)["status"], "refused_below_typical_graph")
            positive = solve_bounded(cell, 5., g, 100000.)["expected"]
            negative = solve_bounded(cell, -5., g, 100000.)["expected"]
            self.assertEqual(positive, [-v for v in negative])
        self.assertEqual(solve_bounded("hard", 1., g, 100000.)["status"], "interpolated_conditional")
        self.assertEqual(solve_bounded("soft", 1., g, 100000.)["status"], "refused_below_typical_graph")
        with self.assertRaises(ValueError):
            solve_bounded("hard", float("nan"), g, 100000.)
        with self.assertRaises(ValueError):
            solve_bounded("hard", 5., g, 123.)
