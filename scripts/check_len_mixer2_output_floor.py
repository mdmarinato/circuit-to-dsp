"""Exact binary32 output rounding floor for the frozen widened diagnostic."""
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
from scripts.check_len_mixer2_vendor_open import vendor_deck, source_review, model_bytes, TL074_SHA, translate_linear_poly, ac_responses, FRACTIONS

WIDE = ("wide_float_literals", "wide_decimal_literals")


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
        rounded = {k: v.astype(np.float32).astype(float) for k,v in traces.items()}
        common = {"rail_v": rail, "pot_resistance_fractions": q, "output1_patched": patched}
        hosts.append({**common, "source_sha256": sha256(src.encode()).hexdigest(),
                      "generated_sha256": hashes, "max_rounding_v": {k: float(np.max(abs(v-rounded[k]))) for k,v in traces.items()},
                      "rounding_changed_samples": {k: int(np.count_nonzero(v!=rounded[k])) for k,v in traces.items()}})
        for drv in range(6):
            target = np.asarray(actual[f"{i}-{drv}"])
            for j, port in enumerate(("out1", "out2")):
                active = (rail, q, patched, drv, port) in fits
                for k, hz in enumerate(FREQS):
                    row = {**common, "driver": drv, "port": port, "active": active, "hz": hz}
                    for name in WIDE:
                        row[name] = verdict(angle[k] @ traces[name][drv,:,j], target[k,j], active)
                        row[name+"_rounded"] = verdict(angle[k] @ rounded[name][drv,:,j], target[k,j], active)
                    rows.append(row)
    return {"scope": "nearest_binary32_rounding_of_widened_diagnostic_output_open_detector",
            "rate": RATE, "frequency_hz": FREQS, "impulse_samples": N,
            "transport": "exact_hexadecimal", "refit": False, "hosts": hosts, "observations": rows,
            "causal_host_qualified": False, "actual_detector_qualified": False,
            "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), separators=(",", ":"), allow_nan=False))
