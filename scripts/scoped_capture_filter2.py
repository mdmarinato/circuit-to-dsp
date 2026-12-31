"""Exact two fixed Filter2 low-pass capture descriptors, no other modes."""
from scripts.run_scoped_filter2 import run, select, metadata, PROFILE, INPUT_HEADER, OUTPUT_HEADER
from scripts.check_scoped_filter2_portability import SOURCE_SHA, WITNESS_SHA, witness_bank
from scripts.scoped_capture_trace import RATE
from scripts.scoped_capture_native import canonical, digest, run_bound

LATENCY = 64
MINIMUM_SETTLE = 48000
SCHEMAS = {.2: "scoped-capture-filter2-lp-q02-model-v1", .8: "scoped-capture-filter2-lp-q08-model-v1"}


def identity_bytes(q):
    source, profile = select(q)
    witness = witness_bank()[q]
    return canonical({
        "schema": SCHEMAS[q], "profile": PROFILE, **metadata(q),
        "model_delay_samples": LATENCY, "minimum_scoring_start_samples": MINIMUM_SETTLE,
        "input_channels": list(INPUT_HEADER), "output_channels": list(OUTPUT_HEADER),
        "source_sha256": digest(profile["source"].encode()),
        "harness_sha256": digest(source["harness"].encode()),
        "source_receipt_sha256": SOURCE_SHA, "portability_receipt_sha256": WITNESS_SHA,
        "prior_measurement_receipts_sha256": source["receipt_sha256"],
        "original_host_identity": profile["original_identity"], "trace_witness": witness["trace_witness"],
    })


def predict(inputs, model, q):
    def runner(source, destination):
        return run(q, RATE, source, destination)
    return run_bound(inputs, model, identity_bytes(q), runner, {
        **metadata(q), "output_channels": list(OUTPUT_HEADER),
    }, {}, OUTPUT_HEADER, "witness_sha256", "trace_witness")


if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--Q-fraction", type=float, required=True, choices=tuple(SCHEMAS))
    a = p.parse_args()
    sys.stdout.buffer.write(identity_bytes(a.Q_fraction))
