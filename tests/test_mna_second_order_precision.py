"""Direct-form precision attribution is tied to emitted native arithmetic."""

from pathlib import Path
import shutil
import unittest

from scripts import check_mna_second_order_precision as precision

ROOT=Path(__file__).resolve().parents[1]


class AttributionScopeTests(unittest.TestCase):
    def test_unrecognized_cpp_cannot_be_attributed(self):
        with self.assertRaisesRegex(ValueError,"Unrecognized"):
            precision.coefficients("float Circuit_filter_sample() { return 0; }")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class NativeAttributionTests(unittest.TestCase):
    def test_all_three_series_rlc_candidates_pass_existing_and_native_gates(self):
        for name in precision.CASES:
            with self.subTest(name=name):
                row=precision.run_case(name)
                self.assertTrue(row["candidate_product_gate"])
                self.assertTrue(row["candidate_native_gate"])
                self.assertLessEqual(row["candidate_vs_product_js_peak_v"],1e-10)
                self.assertLessEqual(row["candidate_native_vs_js_peak_v"],1e-7)
                self.assertLessEqual(row["emulation_vs_native_peak_v"],1e-9)
                self.assertGreater(row["coefficient_rounding_only_peak_v"],0)
                self.assertGreater(row["arithmetic_rounding_component_peak_v"],0)
                self.assertEqual(len(row["candidate_cpp_sha256"]),64)
