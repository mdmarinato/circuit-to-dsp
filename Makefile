PYTHON ?= python3
NODE ?= node
SCAN_REPORT ?= build/degraded-scans.json
RC_REPORT ?= build/rc-fidelity.json
NETLIST_REPORT ?= build/verified-netlists.json
INDEPENDENT_SCAN_REPORT ?= build/independent-scans.json

.PHONY: verify fidelity-report recognition-report netlist-report
verify: fidelity-report recognition-report netlist-report
	$(PYTHON) scripts/prepare_reference.py
	$(PYTHON) scripts/build_library.py --check
	$(PYTHON) scripts/build_live.py --check
	$(NODE) scripts/check_falstad_oscillator.cjs
	$(NODE) scripts/check_monotron.cjs
	$(PYTHON) scripts/check_bmc011.py
	$(PYTHON) scripts/check_drive.py
	$(PYTHON) -m unittest discover -s tests -v
	mkdir -p "$(dir $(SCAN_REPORT))"
	$(PYTHON) scripts/check_degraded_scans.py "$(SCAN_REPORT)"
	$(PYTHON) scripts/check_examples.py
	$(PYTHON) scripts/build_lab.py --check --compiler node_modules/.bin/vultc
	$(PYTHON) scripts/check_studio.py

fidelity-report:
	$(PYTHON) scripts/report_rc_fidelity.py --out "$(RC_REPORT)"

recognition-report:
	$(PYTHON) scripts/report_independent_scans.py --out "$(INDEPENDENT_SCAN_REPORT)"

netlist-report:
	$(PYTHON) scripts/report_netlists.py --out "$(NETLIST_REPORT)"
