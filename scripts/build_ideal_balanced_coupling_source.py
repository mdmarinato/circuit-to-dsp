"""Original generic four-load matched differential Vult source-only archive."""
import argparse
import io
import json
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_ideal_balanced_coupling_kernels import RECEIPTS, verify_receipt, source, DIFF_LOADS

TARGET = ROOT / "web/ideal-balanced-coupling-source.zip"
README = """# Generic ideal matched differential coupling — source only

This original Vult source bank calculates a bounded ideal passive matched
differential voltage transfer, not the complete BMC047, actual device,
installation, phantom protection, or plug-in. Fixed sample rate 48,000 Hz,
explicit selection of one of four hypothetical differential loads (600,
2000, 10000, 100000 ohms). Compile only one named Circuit.vult at a time.
Call route(x) once per sample in a continuous zero-initialized state, with
the first input exactly zero and each input finite within +/-0.1 V.
Read both signed observations. The positive-only process(x) entry is not
a stereo plug-in. No hidden resampling, clipping or gain normalization.

All four exact sources passed the matched pulse JS/native diagnostic.
Independent multitone holdout applies only to 2000 and 100000 ohms.
Receipts preserve the scope, not physical equivalence. No vendor drawing,
manufacturer model, recording, firmware, compiled binary or executable.
"""


def members(receipt_override=None):
    items = {"README.md": README.encode()}
    for name, (digest, loads) in RECEIPTS.items():
        raw = ((ROOT / f"database/source-revision-audits/ideal-balanced-coupling-{name}.json").read_bytes()
               if receipt_override is None or name not in receipt_override else receipt_override[name])
        verify_receipt(raw, digest, loads)
        items[f"verification/{name}.json"] = raw
    for load in DIFF_LOADS:
        items[f"load-{int(load)}/Circuit.vult"] = source(load).encode()
    manifest = {"scope": "original_generic_ideal_source_only", "rate_Hz": 48000,
                "hypothetical_loads_ohm": list(DIFF_LOADS),
                "independent_multitone_holdout_ohm": list(RECEIPTS["holdout-679"][1]),
                "members": {k: {"bytes": len(v), "sha256": sha256(v).hexdigest()} for k, v in items.items()},
                "compiled_binary_included": False, "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}
    items["manifest.json"] = (json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()
    return items


def build(receipt_override=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in sorted(members(receipt_override).items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return buf.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = build()
    if args.check:
        if TARGET.read_bytes() != output:
            raise ValueError("Original source archive differs")
    else:
        TARGET.write_bytes(output)
    print("Exact four-load original generic source ZIP verified.")
