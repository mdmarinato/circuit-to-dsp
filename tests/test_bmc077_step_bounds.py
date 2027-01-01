"""Compare the integer ladder with independent nodal solves and all word increments."""
from fractions import Fraction
from unittest import TestCase

from scripts import check_bmc077_step_bounds as bounds
from scripts import check_bmc077_stress as stress
from scripts.check_bmc077_ladder_codes import bits


class StepBoundsTests(TestCase):
    def test_all_carries_with_nominal_and_unequal_resistors(self):
        nominal = tuple(map(int, stress.NOMINAL))
        perturbed = [r + 137 * (i - 5) for i, r in enumerate(nominal)]
        for r in (nominal, perturbed):
            weights, denominator = bounds.weights(r)
            increments, divisor = bounds.steps(r)
            outputs = [Fraction(5 * sum(w*b for w, b in zip(weights, bits(i), strict=True)),
                                denominator) for i in range(64)]
            for i, voltage in enumerate(outputs):
                self.assertAlmostEqual(float(voltage), stress.ladder(i, r)[0], places=13)
                if i:
                    rising = 6 - (i & -i).bit_length()
                    self.assertEqual(voltage - outputs[i-1], Fraction(increments[rising], divisor))
            if r == nominal:
                self.assertEqual(outputs, [Fraction(5*i, 64) for i in range(64)])

    def test_existing_endpoint_stresses_against_independent_matrix(self):
        for ppm, rejected in ((1000, 0), (10000, 0), (50000, 1914)):
            exact = bounds.minimum(ppm)
            matrix = stress.corners(ppm / 1_000_000)
            self.assertEqual(exact["nonincreasing_corners"], rejected)
            self.assertEqual(exact["start_code"], 31)
            self.assertEqual(matrix["nonmonotonic"], rejected)
            self.assertAlmostEqual(float(Fraction(exact["minimum_v"])), matrix["min_step_v"], places=12)
            self.assertEqual(exact["tenths_ohm"], [round(r*10) for r in matrix["worst_ohm"]])

    def test_invalid_domain_and_wrong_termination(self):
        for ppm in (-1, 0, 1_000_000, True, .05):
            with self.assertRaises(ValueError):
                bounds.minimum(ppm)
        for r in ([1]*11, [1]*13, [1]*11+[0], [1]*11+[True]):
            with self.assertRaises(ValueError):
                bounds.weights(r)
        self.assertNotEqual(bounds.steps([2]*6+[1]*5+[2]), bounds.steps([2]*6+[1]*6))

    def test_one_ppm_boundary_and_128_independent_voltages(self):
        low, high = bounds.bracket()
        self.assertEqual((low["ppm"], high["ppm"]), (15389, 15390))
        for row, count, direction in ((low, 0, 1), (high, 1, -1)):
            self.assertEqual(row["nonincreasing_corners"], count)
            self.assertEqual(row["start_code"], 31)
            self.assertGreater(direction * Fraction(row["minimum_v"]), 0)
            result = bounds.witness_check(row)
            self.assertEqual(result["passed"], 64)
            self.assertGreater(direction * result["carry_step_v"], 0)

    def test_incomplete_or_invalid_reference_and_wrong_direction_fail(self):
        from unittest.mock import patch
        row = bounds.minimum(15390)
        for readings in ([0.]*63, [0.]*65, [float("nan")]*64):
            with patch.object(stress, "spice_bank", return_value=readings), self.assertRaises(ValueError):
                bounds.witness_check(row)
        with self.assertRaisesRegex(ValueError, "direction"):
            bounds.witness_check(row | {"minimum_v": str(-Fraction(row["minimum_v"]))})
