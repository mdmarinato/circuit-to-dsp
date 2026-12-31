"""Polyphase optimization must retain direct causal FIR and compiled behavior."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly


class PolyphaseHostTests(unittest.TestCase):
    def test_phase_population_and_exact_operation_bound(self):
        for factor in poly.FACTORS:
            with self.subTest(factor=factor):
                for interpolate in (False, True):
                    phases = poly.phase_taps(factor, interpolate=interpolate)
                    self.assertEqual(len(phases), factor)
                    self.assertEqual([len(p) for p in phases], [65] + [64] * (factor-1))
                    self.assertEqual(sum(map(len, phases)), len(direct.taps(factor)))
                self.assertEqual(2 * len(direct.taps(factor)) * factor //
                                 (2 * len(direct.taps(factor))), factor)

    def test_odd_block_stream_and_impulse_delay_match_direct(self):
        impulse = np.zeros(517)
        impulse[0] = 1.
        impulse[113] = .125
        blocks = direct.partition(len(impulse))
        for factor in (1, *poly.FACTORS):
            with self.subTest(factor=factor):
                a = direct.interpolate(impulse, factor)
                b = poly.interpolate(impulse, factor, blocks)
                np.testing.assert_allclose(a, b, atol=1e-12, rtol=0)
                da = direct.decimate(a, factor)
                db = poly.decimate(b, factor, blocks)
                np.testing.assert_allclose(da, db, atol=1e-12, rtol=0)
                self.assertEqual(int(np.argmax(abs(db))), 0 if factor == 1 else 64)

    def test_causal_prefixes_and_invalid_streams(self):
        for factor in poly.FACTORS:
            self.assertEqual(poly.prefix_witness(factor)["status"], "measured")
        for fn in (lambda: poly.interpolate([1., np.nan], 2),
                   lambda: poly.interpolate([1.], 2, [2]),
                   lambda: poly.decimate([1., 2., 3.], 2),
                   lambda: poly.phase_taps(3, interpolate=True)):
            with self.assertRaises(ValueError):
                fn()

    def test_actual_polyphase_wire_and_alias_witness(self):
        for factor in poly.FACTORS:
            row = direct.resampler_witness(factor, interpolator=poly.interpolate,
                                           decimator=poly.decimate)
            self.assertEqual(row["status"], "measured")
            self.assertEqual(row["wire_peak_index"], 64)
            self.assertTrue(all(x["passed"] for x in row["images"] + row["aliases"]))

    def test_compiled_path_and_stream_state_match_direct(self):
        case = rates.population()[0]
        f, refs, ratios = direct.nominal_reference(case)
        row = poly.attempt(case, "C", 4, "ordinary", f, refs["C"], ratios["C"], None)
        self.assertEqual(row["status"], "measured")
        self.assertLessEqual(max(row["peak_differences"].values()), 1e-12)
        self.assertEqual(row["original_identity"]["meets_diagnostic_target"],
                         row["poly_identity"]["meets_diagnostic_target"])
        witness = poly.state_witness(case, "C", 4, "ordinary")
        self.assertEqual(witness["status"], "measured")
        self.assertGreater(witness["negative_reset_difference"], 1e-6)

    def test_prior_report_tamper_is_rejected(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "wrong.json"
            file.write_text("{}")
            with self.assertRaisesRegex(ValueError, "exact checkpoint"):
                poly.prior_map(file)
