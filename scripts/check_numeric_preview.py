"""Run a selected, serial numerical preview regression and emit a Git-bound receipt."""

from contextlib import redirect_stdout
import json
import platform
import sys
import unittest
from unittest.mock import patch

from scripts.check_factory_release import ROOT, check_source_identity, source_state

# Use explicit reviewed inputs; discovering all tests would run media checks.
MODULES = (
    "test_ardour_leveler_session", "test_attenuator_cli", "test_attenuator_model", "test_bipolar_relaxation_reference",
    "test_circuitjs", "test_circuitjs_bipolar_inspection", "test_circuitjs_bipolar_phase", "test_circuitjs_ecl_tank",
    "test_circuitjs_relaxation_engine", "test_circuitjs_timer_feedback", "test_circuitjs_timer_inspection", "test_circuitjs_vco_wrap", "test_compressor_retrigger", "test_compressor_v2_bias", "test_compressor_spacing", "test_connected_node_diagnostics", "test_diode_bias_incremental", "test_diode_reverse_reference",
    "test_easyeda_schematic_headers", "test_easyeda_stack_headers", "test_ecl_fixed_step", "test_ecl_native_clock", "test_ecl_native_lab", "test_ecl_ngspice_reference", "test_exponent_wdf", "test_external_altium_vco_study", "test_f540_two_tone", "test_floating_mixed_diode", "test_factory_compressor_sampling", "test_factory_holdout_runner", "test_factory_release_receipt", "test_ca72_vco_dependencies", "test_ca72_r8_reference",
    "test_gate6_capture_inventory", "test_gate6_scope_csv", "test_http_intake_formats", "test_http_kicad",
    "test_kicad_hierarchy", "test_kicad_passive_boundary", "test_kicad_passive_pair", "test_kicad_pins", "test_kicad_spice_upload", "test_ltspice_asc_inventory", "test_ltspice_asy_inventory", "test_ltspice_tl072_duplicate",
    "test_native_finite_opamp", "test_native_loaded_follower", "test_numeric_preview", "test_owned_bjt_static", "test_loaded_bjt_dc", "test_f540_bjt_reference", "test_owned_jfet_feedthrough",
    "test_pdf_field_compare", "test_release_preflight", "test_second_order_precision", "test_spicelite_uic", "test_spice_dependency_dispatch",
    "test_that4301_input_bias", "test_that4301_rms_reference", "test_that4301_vca_reference",
    "test_t_feedback_oracle", "test_t_feedback_product", "test_text_netlist", "test_timer_trigger_window", "test_verify_factory_receipt",
)
OMITTED = {
    "test_http_kicad.HttpKiCadTest.test_native_annotated_drive_matches_spice_export":
        "Generates a WAV as part of native drive export.",
    "test_kicad_pins.PinAuditTests.test_bundled_schematics":
        "Mixed bundled schematic audit invokes WAV diagnostics for nonlinear fixtures.",
}


def leaf_tests(suite):
    for child in suite:
        if isinstance(child, unittest.TestSuite):
            yield from leaf_tests(child)
        else:
            yield child


def selection(tests, omitted):
    tests = {test.id(): test for test in _unique_tests(tests)}
    if not omitted.keys() <= tests.keys():
        raise ValueError("The named omission no longer matches the selected tests.")
    chosen = [test for name, test in tests.items() if name not in omitted]
    if not chosen:
        raise ValueError("No selected test cases.")
    return chosen


def _unique_tests(tests):
    seen = set()
    for test in tests:
        if test.id() in seen:
            raise ValueError(f"Duplicate test ID: {test.id()}")
        seen.add(test.id())
        yield test


def run():
    start = source_state(ROOT)
    receipt = {
        "schema": "circuit2dsp-numeric-preview-1",
        "scope": "selected Python regression; not complete qualification",
        "complete_qualification": False,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "modules": list(MODULES),
        "omitted": OMITTED,
        "status": "failed",
    }
    if start.get("worktree_dirty") is not False:
        return {**receipt, "source_identity": check_source_identity(start, None)}
    sys.path.insert(0, str(ROOT / "tests"))
    loader = unittest.TestLoader()
    try:
        with patch("wave.open", side_effect=AssertionError("No WAV input or generation")), \
             patch("wave.Wave_write.__init__", side_effect=AssertionError("No WAV generation")), \
             patch("wave.Wave_read.__init__", side_effect=AssertionError("No WAV input")):
            loaded = loader.loadTestsFromNames(MODULES)
            if loader.errors:
                raise ValueError("\n".join(loader.errors))
            chosen = selection(leaf_tests(loaded), OMITTED)
            result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(unittest.TestSuite(chosen))
        receipt.update(
            selected=[test.id() for test in chosen], ran=result.testsRun,
            failures=[(test.id(), detail) for test, detail in result.failures],
            errors=[(test.id(), detail) for test, detail in result.errors],
            skips=[(test.id(), reason) for test, reason in result.skipped],
            expected_failures=[test.id() for test, _ in result.expectedFailures],
            unexpected_successes=[test.id() for test in result.unexpectedSuccesses],
        )
        complete = (result.wasSuccessful() and result.testsRun == len(chosen)
                    and not result.skipped and not result.expectedFailures)
    except ValueError as exc:
        complete = False
        receipt["error"] = str(exc)
    finally:
        sys.path.pop(0)
    identity = check_source_identity(start, source_state(ROOT))
    receipt["source_identity"] = identity
    if complete and identity["status"] == "passed":
        receipt["status"] = "passed"
    return receipt


def main():
    # Selected tests may print diagnostics (including mocked child results).
    # Keep stdout machine-readable for consumers of the JSON receipt.
    with redirect_stdout(sys.stderr):
        receipt = run()
    print(json.dumps(receipt, indent=2))
    return int(receipt["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
