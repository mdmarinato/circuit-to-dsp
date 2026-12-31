"""Exact single fixed six-input/two-output Adder native capture adapter."""
from scripts.export_scoped_adder import select, portability_profile, RECEIPTS, PORTABILITY_SHA
from scripts.run_scoped_adder import run, INPUT_HEADER, OUTPUT_HEADER
from scripts.scoped_capture_trace import RATE
from scripts.scoped_capture_native import canonical, digest, run_bound

RAIL = 12
BOUNDARY = (470, 5600, 100000)
LATENCY = 64
PROFILE = "len-popp-precision-adder-scoped-causal-reference"


def identity_bytes():
    source, host, original, _ = select(RAIL, BOUNDARY)
    witness, _ = portability_profile(RAIL, BOUNDARY)
    return canonical({
        "schema": "scoped-capture-adder-model-v1", "profile": PROFILE,
        "rail_v": RAIL, "source_load_ohm": list(BOUNDARY), "all_jacks_plugged": True,
        "base_rate_hz": RATE, "internal_rate_hz": 384000, "model_delay_samples": LATENCY,
        "input_channels": list(INPUT_HEADER), "output_channels": list(OUTPUT_HEADER),
        "source_sha256": digest(source.encode()), "harness_sha256": digest(host.encode()),
        "source_receipts_sha256": RECEIPTS, "portability_receipt_sha256": PORTABILITY_SHA,
        "original_host_identity": original, "trace_witness": witness["exact_trace_witness"],
        "AC_deviation_only": True, "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
    })


def predict(inputs, model):
    def runner(source, destination):
        return run(RAIL, BOUNDARY, RATE, source, destination)
    return run_bound(inputs, model, identity_bytes(), runner, {
        "rail_v": RAIL, "source_load_ohm": list(BOUNDARY),
        "output_channels": list(OUTPUT_HEADER),
    }, {}, OUTPUT_HEADER, "witness_receipt_sha256", "exact_trace_witness")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 1:
        raise SystemExit("Use python -m scripts.scoped_capture_adder; no arguments.")
    sys.stdout.buffer.write(identity_bytes())
