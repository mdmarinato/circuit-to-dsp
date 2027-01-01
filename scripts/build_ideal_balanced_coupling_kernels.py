"""Build four static generic matched differential Vult factories from measured sources."""
import argparse
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_ideal_balanced_coupling_runtime import source, DIFF_LOADS, RATE

TARGET = ROOT / "web/ideal-balanced-coupling-kernels.js"
RECEIPTS = {
    "runtime-677": ("f119515d68911c5d0fd6fef60899e47c240ada9a94df8d99c5418ac47ca86ee0", tuple(DIFF_LOADS)),
    "holdout-679": ("77325e0efe9fbdd0b33dee9629465c188b8ac21ca9dc3ee20c9cc1fcf2fa5920", (2000., 100000.)),
}


def verify_receipt(raw, digest, loads):
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Exact measured receipt differs")
    receipt = json.loads(raw)
    rows = receipt["rows"]
    if (receipt["sample_rate_Hz"] != RATE or receipt["physical_fidelity"] != "not_run"
            or receipt["whole_circuit_DSP_qualified"] is not False
            or receipt["passes"] != len(loads) or receipt["cases"] != len(loads)
            or tuple(row["fixed_hypothetical_differential_load_ohm"] for row in rows) != loads):
        raise ValueError("Measured scope differs")
    for row, load in zip(rows, loads):
        if row["pass"] is not True or row["source_sha256"] != sha256(source(load).encode()).hexdigest():
            raise ValueError("Measured source differs")
    return loads


def build():
    for name, (digest, loads) in RECEIPTS.items():
        raw = (ROOT / f"database/source-revision-audits/ideal-balanced-coupling-{name}.json").read_bytes()
        verify_receipt(raw, digest, loads)
    entries = []
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "Circuit.vult"
        for load in DIFF_LOADS:
            code = source(load)
            p.write_text(code)
            compiled = subprocess.check_output([ROOT / "node_modules/.bin/vultc", "-jscode", p],
                                               text=True, timeout=30)
            if not all("this.Circuit_route" + suffix in compiled for suffix in
                       (" = function", "_init", "_ret_0", "_ret_1")):
                raise ValueError("Incomplete Vult two-output route")
            metadata = {"loadOhm": int(load), "rateHz": RATE, "sourceSha256": sha256(code.encode()).hexdigest(),
                        "jsSha256": sha256(compiled.encode()).hexdigest(),
                        "holdoutQualified": load in RECEIPTS["holdout-679"][1]}
            entries.append("  Object.freeze({" + json.dumps(metadata, separators=(",", ":"))[1:-1] +
                           ",create:function(){\n    const e={};\n    (function(){\n" +
                           "\n".join(line.rstrip() for line in compiled.splitlines()) +
                           "\n    }).call(e);\n    return e;\n  }})")
    return ("// Generated static generic ideal matched differential profiles; no runtime eval.\n"
            "globalThis.idealBalancedCouplingKernels = Object.freeze([\n" +
            ",\n".join(entries) + "\n]);\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = build()
    if args.check:
        if TARGET.read_text() != output:
            raise ValueError("Static ideal balanced coupling bank is stale")
    else:
        TARGET.write_text(output)
    print("Exact static ideal balanced coupling bank verified.")
