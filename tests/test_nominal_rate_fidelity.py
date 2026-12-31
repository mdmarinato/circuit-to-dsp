"""Keep the internal-rate diagnostic population and evidence axes distinct."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as study


class NominalRateFidelityTests(unittest.TestCase):
    def test_population_is_reproducible_and_complete(self):
        rows = study.population()
        self.assertEqual(len(rows), 15)
        self.assertEqual(sum(len(r.outputs) for r in rows), 40)
        self.assertEqual(len(study.SPOTS), 12)
        self.assertEqual(rows, study.population())
        # Lock the first/last tolerance draws and family-to-draw identity.
        self.assertEqual(rows[1].tolerance_bps, (361, None, -541))
        self.assertEqual(rows[6].tolerance_bps, (395, -793, 759))
        self.assertEqual(rows[-1].tolerance_bps, (-419, 774, 965))
        self.assertEqual(len({study.deck(r) for r in rows}), 15)
        for row in rows:
            r, l, c = row.tolerance_bps
            self.assertLessEqual(abs(r), 500)
            self.assertTrue(l is None or abs(l) <= 1000)
            self.assertLessEqual(abs(c), 1000)

    def test_analog_voltage_conservation_and_independent_mapping(self):
        for case in study.population():
            frequencies = study.frequency_grid(case)
            self.assertEqual(frequencies[0], 20.)
            self.assertEqual(frequencies[-1], 21600.)
            self.assertIn(20000., frequencies)
            with self.subTest(case=case.name):
                nominal = study.analog(case, frequencies)
                np.testing.assert_allclose(sum(nominal.values()), 1., atol=1e-13, rtol=0)
                for rate in study.RATES:
                    warped = study.mapped_frequencies(case, np.array([case.anchor]), rate, "prewarp")
                    self.assertAlmostEqual(warped[0], case.anchor, places=9)
                    for mode in study.MODES:
                        expected = study.analog(case, study.mapped_frequencies(case, frequencies, rate, mode))
                        for output in case.outputs:
                            actual = study.discrete(case, output, frequencies, rate, mode)
                            self.assertLessEqual(study.comparison_ratio(actual, expected[output]), 1.)
                            _, poles = study.coefficients(case, output, rate, mode)
                            self.assertLess(max(abs(np.roots(poles))), 1.)

    def test_invalid_reference_input_fails_closed(self):
        row = study.population()[0]
        for values in (np.array([0.]), np.array([24000.]), np.array([np.nan]), np.array([[1000.]])):
            with self.subTest(values=values), self.assertRaises(ValueError):
                study.mapped_frequencies(row, values, 48000, "ordinary")
        with self.assertRaisesRegex(ValueError, "Unity source"):
            study.drop_probes(row, [[.9, .25]])
        with self.assertRaises(ValueError):
            study.comparison_ratio(np.array([1., 2.]), np.array([1.]))

    def test_ngspice_mapped_accuracy_does_not_imply_nominal_fidelity(self):
        case = next(row for row in study.population() if row.name == "higher_q_rlc:0")
        report = study.evaluate_network(case)
        self.assertEqual(report["status"], "measured")
        for row in report["outputs"].values():
            self.assertLessEqual(row["nominal_reference_ratio"], 1.)
            self.assertTrue(all(rate["status"] == "measured"
                                for entries in row["mappings"].values() for rate in entries))
        load = report["outputs"]["L"]
        self.assertFalse(load["mappings"]["ordinary"][0]["meets_diagnostic_target"])
        self.assertEqual(load["minimum_rate"], {"ordinary": 384000, "prewarp": 96000})
        self.assertGreater(load["mappings"]["ordinary"][0]["metrics"]["max_phase_deg"], 20.)

    def test_real_compiled_spot_has_complete_impulse_and_identity(self):
        case = next(row for row in study.population() if row.name == "higher_q_rlc:0")
        spot = study.compiled_spot(case, "L", 192000, "prewarp")
        self.assertEqual(spot["status"], "measured")
        self.assertLessEqual(spot["tail_peak"], study.TAIL_LIMIT)
        self.assertTrue(study.within_implementation_limits(spot["errors"]))
        for key in ("source_sha256", "compiler_sha256", "trace_sha256", "stimulus_sha256"):
            self.assertRegex(spot[key], r"^[0-9a-f]{64}$")
