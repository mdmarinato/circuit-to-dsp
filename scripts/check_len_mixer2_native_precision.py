"""Attribute native nominal reverse-path refusals without refitting.

Compare original generated float code with two diagnostic widened copies.
One preserves the exact binary32 literal values; the other preserves the
emitted decimal literals. Neither changes section ordering or denominator.
Use exact hexadecimal output transport, not a decimal capture approximation.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates, FREQS, RATE, N
from scripts.check_len_mixer2_discrete import joint_source, verdict
from scripts.check_len_mixer2_vendor_open import vendor_deck, source_review, model_bytes, TL074_SHA, translate_linear_poly, ac_responses, FRACTIONS

COMPILER = ROOT / "node_modules/.bin/vultc"
VARIANTS = ("native_float", "wide_float_literals", "wide_decimal_literals")
LITERAL = re.compile(r"(?<![\w.])(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?f\b")


def widen(code, preserve_float_literals):
    if not re.search(r"\bfloat\b", code) and not LITERAL.search(code):
        return code
    result = re.sub(r"\bfloat\b", "double", code)
    return result if preserve_float_literals else LITERAL.sub(lambda m: m.group()[:-1], result)


def capture(source, n=N, *, variants=VARIANTS):
    if not variants or not set(variants) <= set(VARIANTS) or len(set(variants)) != len(variants):
        raise ValueError("Require explicit unique capture variants.")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "Circuit.vult").write_text(source)
        subprocess.run([COMPILER, "-ccode", "-o", "circuit", "Circuit.vult"],
                       cwd=work, check=True, capture_output=True, timeout=30)
        names = ("circuit.cpp", "circuit.h", "circuit.tables.h")
        raw = {name: (work / name).read_text() for name in names}
        # Explicitly limit the transformation to the generated scalar linear
        # program. A helper call or opaque table could retain float arithmetic.
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        (work / "host.cpp").write_text('''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);
for(int side=0;side<6;side++){Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,''' +
            ",".join(f"(i==0&&side=={j})?1.f:0.f" for j in range(6)) +
            ''');std::cout<<std::hexfloat<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<std::defaultfloat<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\\n";}}}
''')
        results = {}
        hashes = {}
        for variant in variants:
            generated = raw if variant == "native_float" else {
                k: widen(v, variant == "wide_float_literals") for k, v in raw.items()}
            for name, content in generated.items():
                (work / name).write_text(content)
            hashes[variant] = {k: sha256(v.encode()).hexdigest() for k, v in generated.items()}
            subprocess.run([shutil.which("c++"), "-O2", "-std=c++17", "-ffp-contract=off",
                            "-I", str(ROOT / "plugins"), "circuit.cpp", "host.cpp", "-o", "host"],
                           cwd=work, check=True, capture_output=True, timeout=30)
            payload = subprocess.check_output([work / "host", str(n)], timeout=30)
            if payload != subprocess.check_output([work / "host", str(n)], timeout=30):
                raise ValueError("Native exact hexadecimal replay differs.")
            trace = np.asarray([[float.fromhex(v) for v in line.split()[:2]]
                                for line in payload.decode().splitlines()]).reshape(6, n, 2)
            if not np.isfinite(trace).all():
                raise ValueError("Non-finite native trace.")
            if variant == "native_float" and not np.array_equal(trace, trace.astype(np.float32).astype(float)):
                raise ValueError("Native capture is not exact binary32.")
            results[variant] = trace
            if variant == "native_float":
                decimal = np.asarray([[float(v) for v in line.split()[2:]]
                                      for line in payload.decode().splitlines()]).reshape(6, n, 2)
                if not np.array_equal(trace, decimal.astype(np.float32).astype(float)):
                    raise ValueError("Decimal diagnostic does not round-trip binary32.")
                results["native_decimal9"] = decimal
        return results, hashes


def measure(directory, model_path):
    if source_review(directory)["coverage"]["observed_contact_count"] != 226:
        raise ValueError("Original source topology differs.")
    fits = qualified_candidates()
    model = translate_linear_poly(model_bytes(model_path, TL074_SHA))
    cases = list(itertools.product((12, 15), FRACTIONS, (False, True)))
    actual = ac_responses({
        f"{i}-{drv}": vendor_deck(model, (True,)*6, patched, q, drv, rail)
        for i, (rail, q, patched) in enumerate(cases) for drv in range(6)},
        FREQS, probes=("out1", "out2"))
    angle = np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/RATE, np.arange(N)))
    rows, hosts = [], []
    for i, (rail, q, patched) in enumerate(cases):
        src = joint_source(fits, rail, q, patched, RATE)
        traces, hashes = capture(src)
        common = {"rail_v": rail, "pot_resistance_fractions": q, "output1_patched": patched}
        hosts.append({**common, "source_sha256": sha256(src.encode()).hexdigest(),
                      "generated_sha256": hashes,
                      "final64_v": {name: float(np.max(abs(v[:, -64:, :]))) for name, v in traces.items()},
                      "max_native_wide_float_v": float(np.max(abs(traces["native_float"]-traces["wide_float_literals"]))),
                      "max_wide_float_wide_decimal_v": float(np.max(abs(traces["wide_float_literals"]-traces["wide_decimal_literals"])))})
        for drv in range(6):
            target = np.asarray(actual[f"{i}-{drv}"])
            for j, port in enumerate(("out1", "out2")):
                active = (rail, q, patched, drv, port) in fits
                for k, hz in enumerate(FREQS):
                    row = {**common, "driver": drv, "port": port, "active": active, "hz": hz}
                    for name, trace in traces.items():
                        row[name] = verdict(angle[k] @ trace[drv, :, j], target[k, j], active)
                    rows.append(row)
    return {"scope": "generated_cpp_precision_attribution_explicit_open_detector_only",
            "rate": RATE, "frequency_hz": FREQS, "impulse_samples": N,
            "transport": "exact_hexadecimal_with_same_capture_decimal9_control", "refit": False, "hosts": hosts,
            "observations": rows, "causal_host_qualified": False, "actual_detector_qualified": False,
            "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), separators=(",", ":"), allow_nan=False))
