"""Bounded native CSV runner for only two already-observed Filter2 LP profiles.

Fixed simultaneous patched-input translated AC-deviation reference. No dynamic
controls, mode switch, DC/startup, full circuit, PCB or physical qualification.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_scoped_attenuverter import parse_input, INPUT_HEADER, OUTPUT_HEADER, MAX_BYTES, MAX_ABS_V
from scripts.check_scoped_filter2_portability import bank, qualify, witness_bank, BASE, FACTOR
from scripts.check_len_adder_host import native_render
from scripts.check_native_polyphase_host import native_executable

PROFILES = (.2, .8)
PROFILE = "len-popp-filter2-scoped-causal-lowpass-reference"


def select(q):
    if type(q) is not float or q not in PROFILES:
        raise ValueError("Require exact observed low-pass Q resistance fraction.")
    source = bank()
    profiles = [p for p in source["profiles"] if p["Q_resistance_fraction"] == q]
    if len(profiles) != 1:
        raise ValueError("Exact profile absent.")
    return source, profiles[0]


def metadata(q):
    source, _ = select(q)
    return {
        "mode": source["mode"], "frequency_resistance_fraction": source["frequency_resistance_fraction"],
        "Q_resistance_fraction": q, "input_gain_resistance_fraction": source["input_gain_resistance_fraction"],
        "source_ohm": source["source_ohm"], "load_ohm": source["load_ohm"],
        "rail_v": source["rail_v"], "jack_patched": source["jack_patched"],
        "observed_settle_samples": source["observed_settle_samples"],
        "base_rate_hz": BASE, "internal_rate_hz": BASE * FACTOR, "latency_samples": source["latency_samples"],
        "whole_circuit_DSP_qualified": False, "actual_vendor_model_qualified": False,
        "short_settle_qualified": False, "transient_qualified": False, "physical_fidelity": "not_run",
        "AC_deviation_only": True, "DC_offset_qualified": False, "source_completeness": "partial",
    }


def run(q, rate, input_path, destination):
    destination = Path(destination).absolute()
    if destination.exists() or destination.is_symlink():
        raise ValueError("Use a new destination.")
    path = Path(input_path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Require bounded regular input CSV.")
    data = path.read_bytes()
    x = parse_input(data, rate)
    source, profile = select(q)
    with native_executable(profile["source"], BASE * FACTOR, harness=source["harness"]) as (exe, actual):
        qualification = qualify(exe, actual, profile)
        # qualify recomputed the actual numeric witness and required exact equality.
        qualification["trace_witness"] = witness_bank()[q]["trace_witness"]
        y = native_render(exe, x)
    if y.shape != (len(x), 2) or not np.isfinite(y).all():
        raise ValueError("Invalid actual output shape.")
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(OUTPUT_HEADER)
    writer.writerows(tuple(format(v, ".17g") for v in row) for row in y)
    raw = out.getvalue().encode("ascii")
    report = {"schema_version": 1, "profile": PROFILE, "status": "scoped_reference",
              **metadata(q), "input_sha256": sha256(data).hexdigest(), "output_sha256": sha256(raw).hexdigest(),
              "input_frames": len(x), "output_frames": len(y), "sample_rate_hz": BASE,
              "input_channels": list(INPUT_HEADER), "output_channels": list(OUTPUT_HEADER),
              "input_bound_v": MAX_ABS_V, "host_identity": actual, "compiler_qualification": qualification,
              "script_scope": "fixed low-pass AC-deviation signal reference; arbitrary waveform/startup not qualified"}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".filter2-run-", dir=destination.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        (stage / "output.csv").write_bytes(raw)
        (stage / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        if destination.exists() or destination.is_symlink():
            raise ValueError("Destination appeared.")
        stage.rename(destination)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--Q-fraction", type=float, required=True)
    p.add_argument("--rate", type=int, required=True)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(run(a.Q_fraction, a.rate, a.input, a.out), indent=2, allow_nan=False))
