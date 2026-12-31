"""The native host preserves state and keeps the existing waveform refusal."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_polyphase_host as native


class NativePolyphaseHostTests(unittest.TestCase):
    def test_fixed_spots_and_floor_not_a_qualification(self):
        self.assertEqual(len(native.SPOTS), 15)
        self.assertEqual(len(set(native.SPOTS)), 15)
        self.assertEqual(native.SPOTS[:12], rates.SPOTS)
        self.assertEqual(native.NATIVE_WAVEFORM_V, 1e-7)
        js = np.array([4. + 2e-7])
        rounded = js.astype(np.float32).astype(float)
        m = native.floor_metrics(js, rounded)
        self.assertGreater(m["nearest_f32_vs_js_peak"], 1e-7)
        self.assertEqual(m["native_vs_nearest_f32_peak"], 0.)
        self.assertEqual(m["native_above_limit"], 1)

    def test_actual_native_host_wire_delay_and_stream_state(self):
        case = rates.population()[0]
        wire = native.wire_witness(case, 4)
        self.assertEqual(wire["status"], "measured")
        self.assertEqual(wire["wire_peak_index"], 64)
        state = native.state_witness(case, "C", 4, "ordinary")
        self.assertEqual(state["status"], "measured")
        self.assertTrue(state["same_partition"])
        self.assertTrue(state["fresh_reset"])
        self.assertGreater(state["negative_difference"], 1e-6)

    def test_actual_native_measurement_preserves_refusal_if_over_limit(self):
        case = rates.population()[0]
        f, references, ratios = direct.nominal_reference(case)
        result = native.attempt(case, "C", 192000, "ordinary", f, references["C"], ratios["C"])
        self.assertEqual(result["status"], "measured")
        waveform_ok = max(result["impulse"]["native_vs_js_peak"],
                          result["nonimpulse"]["native_vs_js_peak"]) <= native.NATIVE_WAVEFORM_V
        self.assertEqual(result["native_waveform_ok"], waveform_ok)
        self.assertEqual(result["qualification"], "qualified" if waveform_ok and
                         result["js_implementation_ok"] and result["native_implementation_ok"] else "refused")
        for key in ("source_sha256", "generated_cpp_sha256", "generated_header_sha256", "harness_sha256"):
            self.assertRegex(result["identity"][key], r"^[0-9a-f]{64}$")

    def test_marker_validation_and_bad_values(self):
        # The bounded input and partition guards run before external execution.
        for values, sizes in (([1., np.nan], None), ([1., 2.], [1]), ([], None)):
            with self.assertRaises(ValueError):
                native.native_render("not-executed", values, sizes)
