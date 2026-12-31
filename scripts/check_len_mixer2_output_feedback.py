"""Causal diagnostic residual feedback on unchanged widened output samples."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates, FREQS, RATE, N
from scripts.check_len_mixer2_discrete import joint_source, verdict
from scripts.check_len_mixer2_native_precision import capture
from scripts.check_len_mixer2_output_floor import WIDE
from scripts.check_len_mixer2_vendor_open import vendor_deck, source_review, model_bytes, TL074_SHA, translate_linear_poly, ac_responses, FRACTIONS


def feedback(trace):
    """One independent binary64 residual per output, reset per basis input."""
    if trace.ndim != 3 or trace.shape[-1] != 2 or not np.isfinite(trace).all():
        raise ValueError("Require finite independent two-output traces.")
    resid = np.zeros((trace.shape[0], trace.shape[2]))
    result = np.empty_like(trace)
    residuals = np.empty_like(trace)
    for n in range(trace.shape[1]):
        v = trace[:, n, :] + resid
        rounded = v.astype(np.float32).astype(float)
        resid = v - rounded
        result[:, n, :] = rounded
        residuals[:, n, :] = resid
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite shaped scalar output.")
    return result, residuals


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
        traces, hashes = capture(src, variants=WIDE)
        shaped = {}
        common = {"rail_v": rail, "pot_resistance_fractions": q, "output1_patched": patched}
        stats = {}
        for name, trace in traces.items():
            out, residuals = feedback(trace)
            compare, compare_resid = feedback(trace)
            if not np.array_equal(out, compare) or not np.array_equal(residuals, compare_resid):
                raise ValueError("Reset mismatch.")
            preceding = np.concatenate([np.zeros_like(residuals[:, :1, :]), residuals[:, :-1, :]], axis=1)
            stats[name] = {"max_residual_v": float(np.max(abs(residuals))),
                           "max_error_v": float(np.max(abs(out-trace))),
                           "max_telescoping_sample_error_v": float(np.max(abs((out-trace)-(preceding-residuals)))),
                           "last_residual_v": float(np.max(abs(residuals[:,-1,:]))),
                           "reset_exact": True}
            shaped[name] = out
        hosts.append({**common, "source_sha256": sha256(src.encode()).hexdigest(),
                      "generated_sha256": hashes, "feedback": stats})
        for drv in range(6):
            target = np.asarray(actual[f"{i}-{drv}"])
            for j, port in enumerate(("out1", "out2")):
                active = (rail, q, patched, drv, port) in fits
                for k, hz in enumerate(FREQS):
                    row = {**common, "driver": drv, "port": port, "active": active, "hz": hz}
                    for name in WIDE:
                        row[name+"_nearest"] = verdict(angle[k] @ traces[name][drv,:,j].astype(np.float32).astype(float), target[k,j], active)
                        row[name+"_feedback"] = verdict(angle[k] @ shaped[name][drv,:,j], target[k,j], active)
                    rows.append(row)
    return {"scope": "causal_output_only_scalar_residual_feedback_diagnostic_open_detector",
            "rate": RATE, "frequency_hz": FREQS, "impulse_samples": N, "transport": "exact_hexadecimal",
            "feedback_policy": "adjusted=wide+previous_residual; rounded=nearest_binary32(adjusted); residual=adjusted-rounded",
            "refit": False, "hosts": hosts, "observations": rows, "causal_host_qualified": False,
            "actual_detector_qualified": False, "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), separators=(",", ":"), allow_nan=False))
