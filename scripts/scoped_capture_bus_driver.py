"""Exact fixed two-input/six-observation Bus Driver native capture adapter."""
from scripts.export_scoped_bus_driver import select, metadata, SOURCE_SHA, WITNESS_SHA, SIM_SHA
from scripts.check_scoped_bus_driver_portability import witness_bank
from scripts.run_scoped_bus_driver import run, INPUT_HEADER, OUT_PROBES
from scripts.scoped_capture_trace import RATE
from scripts.scoped_capture_native import canonical, digest, run_bound

RAIL = 12
MASK = (True, True)
CLOSED = True
SOURCE_OHM = 1000
LATENCY = 64
PROFILE = "len-popp-bus-driver-scoped-causal-reference"
OUTPUT_HEADER = OUT_PROBES


def identity_bytes():
    profile, host, _ = select(RAIL, MASK, CLOSED, SOURCE_OHM)
    witness = witness_bank()[(RAIL, MASK, CLOSED, SOURCE_OHM)]
    return canonical({
        "schema": "scoped-capture-bus-driver-model-v1", "profile": PROFILE,
        **metadata(RAIL, MASK, CLOSED, SOURCE_OHM),
        "model_delay_samples": LATENCY, "input_channels": list(INPUT_HEADER),
        "output_channels": list(OUTPUT_HEADER), "input_channel_semantics": ["cv", "gate"],
        "source_sha256": digest(profile["source"].encode()), "harness_sha256": digest(host.encode()),
        "source_receipt_sha256": SOURCE_SHA, "portability_receipt_sha256": WITNESS_SHA,
        "simultaneous_receipt_sha256": SIM_SHA, "original_host_identity": profile["original_identity"],
        "trace_witness": witness["trace_witness"],
    })


def predict(inputs, model):
    def runner(source, destination):
        return run(RAIL, MASK, CLOSED, SOURCE_OHM, RATE, source, destination)
    return run_bound(inputs, model, identity_bytes(), runner, {
        **metadata(RAIL, MASK, CLOSED, SOURCE_OHM),
        "input_channel_semantics": ["cv", "gate"],
    }, {}, OUTPUT_HEADER, "witness_sha256", "trace_witness")


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 1:
        raise SystemExit("Use python -m scripts.scoped_capture_bus_driver; no arguments.")
    sys.stdout.buffer.write(identity_bytes())
