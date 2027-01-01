PYTHON ?= python3
NODE ?= node
SCAN_REPORT ?= build/degraded-scans.json
RC_REPORT ?= build/rc-fidelity.json
NETLIST_REPORT ?= build/verified-netlists.json
INDEPENDENT_SCAN_REPORT ?= build/independent-scans.json

.PHONY: verify unit-tests unit-tests-isolated verify-isolated scan-check audio-check catalog-check studio-check studio-import-check
.PHONY: prepare-reference fidelity-report recognition-report degraded-report netlist-report

# Keep the busiest independent checks first when GNU Make has parallel slots.
verify: unit-tests scan-check fidelity-report studio-import-check audio-check

# Several checks read the PDF and its generated crop. Prepare both once per run.
prepare-reference:
	$(PYTHON) scripts/prepare_reference.py

unit-tests: prepare-reference
	$(PYTHON) -m unittest discover -s tests -v

# Use when the toolchain needs writable config/cache on a read-only HOME.
unit-tests-isolated:
	$(PYTHON) scripts/run_isolated_checks.py unit-tests

verify-isolated:
	$(PYTHON) scripts/run_isolated_checks.py verify

scan-check: recognition-report degraded-report

recognition-report:
	$(PYTHON) scripts/report_independent_scans.py --out "$(INDEPENDENT_SCAN_REPORT)"

degraded-report:
	mkdir -p "$(dir $(SCAN_REPORT))"
	$(PYTHON) scripts/check_degraded_scans.py "$(SCAN_REPORT)"

fidelity-report:
	$(PYTHON) scripts/report_rc_fidelity.py --out "$(RC_REPORT)"

audio-check: comparison-playback-check catalog-check studio-check

.PHONY: comparison-playback-check
comparison-playback-check:
	$(NODE) --test tests/test_comparison_playback.cjs

catalog-check: netlist-report
	$(PYTHON) scripts/build_source_catalog_page.py --check
	$(PYTHON) scripts/build_library.py --check
	$(PYTHON) scripts/check_examples.py
	$(PYTHON) scripts/build_lab.py --check --compiler node_modules/.bin/vultc

netlist-report: prepare-reference
	NODE="$(NODE)" $(PYTHON) scripts/report_netlists.py --out "$(NETLIST_REPORT)"

# Fast control-flow regression; the real browser check still runs separately.
studio-import-check:
	$(PYTHON) scripts/build_scoped_reference_downloads.py --check
	$(PYTHON) scripts/build_scoped_attenuverter_downloads.py --check
	$(PYTHON) scripts/build_scoped_bus_driver_downloads.py --check
	$(PYTHON) scripts/build_scoped_bus_driver_kernels.py --check
	$(PYTHON) scripts/build_scoped_bus_driver_runtime_evidence.py --check
	$(PYTHON) scripts/build_scoped_attenuverter_kernels.py --check
	$(PYTHON) scripts/build_scoped_attenuverter_runtime_evidence.py --check
	$(PYTHON) scripts/build_scoped_adder_kernels.py --check
	$(PYTHON) scripts/build_ideal_loaded_blend_kernel.py --check
	$(PYTHON) scripts/build_ideal_loaded_blend_source.py --check
	$(PYTHON) scripts/build_ideal_balanced_coupling_kernels.py --check
	$(PYTHON) scripts/build_ideal_balanced_coupling_source.py --check
	$(NODE) --test tests/test_ideal_loaded_blend_runtime.cjs tests/test_ideal_loaded_blend_csv.cjs tests/test_ideal_loaded_blend_ui.cjs tests/test_ideal_balanced_coupling_runtime.cjs tests/test_ideal_balanced_coupling_csv.cjs tests/test_ideal_balanced_coupling_ui.cjs
	$(NODE) --test tests/test_t_feedback_studio.cjs tests/test_spice_initial_studio.cjs tests/test_source_completeness_studio.cjs tests/test_harald_710a_studio.cjs tests/test_studio_grounded_opamp.cjs tests/test_studio_input_examples.cjs tests/test_scoped_adder_ui.cjs tests/test_scoped_adder_runtime.cjs tests/test_scoped_attenuverter_ui.cjs tests/test_scoped_attenuverter_runtime.cjs tests/test_scoped_signal_csv.cjs tests/test_scoped_bus_driver_ui.cjs tests/test_scoped_bus_driver_runtime.cjs tests/test_source_catalog_filter.cjs

studio-check: prepare-reference
	$(PYTHON) scripts/check_studio.py

.PHONY: factory-check
FACTORY_OUT ?= build/factory-qualification
FACTORY_BROWSER ?= chromium

factory-check:
	mkdir -p "$(dir $(FACTORY_OUT))"
	$(PYTHON) scripts/check_factory_release.py --out "$(FACTORY_OUT)" --browser "$(FACTORY_BROWSER)"

.PHONY: native-switch-browser-check
native-switch-browser-check:
	$(PYTHON) scripts/check_native_switch_browser.py
