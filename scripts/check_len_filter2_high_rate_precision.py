"""Mathematical mapped SOS precision screen for admitted higher-rate Filter2 fits.

Compare actual frozen nominal AC holdouts after ideal coefficient quantization
to binary32. No processing or compiled execution is implied: this exposes
precision/near-unit pole risk before an expensive true oversampling runner.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_discrete import _sos_at_rate, response, compare, HOLDOUT_SHA
from scripts.check_len_filter2_output_fit import HOLDOUT, LIMITS
from scripts.check_len_filter2_fit_holdout import FIT_SHA, FREQS, key
from scripts.check_len_filter2_high_rate_fit import RATES

RATE_SHA = "5cb9c7c73260ff34c536992271269861276e744a53c6743791e942488482a232"


def check_sections(sections, rate, targets):
    matrix = np.asarray(sections, dtype=float)
    poles = [np.roots(row[3:]) for row in matrix]
    radius = float(max(abs(p) for pair in poles for p in pair))
    out = {"maximum_pole_radius": radius, "stable": bool(radius < 1), "two_holdouts_pass": False}
    if not out["stable"]:
        return out
    for name, grid, ref in targets:
        candidate = response(matrix, grid, rate)
        if not np.isfinite(candidate).all() or min(abs(candidate)) == 0:
            out[name] = {"pass": False, "reason": "Zero or nonfinite response."}
        else:
            out[name] = compare(candidate, ref)
    out["two_holdouts_pass"] = all(out[name]["pass"] for name, _, _ in targets)
    return out


def measure():
    def verified(name, sha):
        raw = (ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest() != sha: raise ValueError("Exact reference differs.")
        return json.loads(raw)
    fit = verified("len-filter2-high-rate-fit-424.json",RATE_SHA)
    tr = verified("len-filter2-output-fit-361.json", FIT_SHA)
    ho = verified("len-filter2-fit-holdout-362.json", HOLDOUT_SHA)
    old = {key(v): v for v in tr["sources"]}; new = {key(v): v for v in ho["rows"]}
    population = [row for row in fit["rows"] if row["order"] == [5,6] and row["two_holdouts_pass"]]
    rows = []
    for row in population:
        rate = row["rate_hz"]
        if rate not in RATES: raise ValueError("Unexpected high rate.")
        k = key(row)
        targets = (("holdout1", HOLDOUT, np.array([complex(*v) for v in old[k]["holdout_AC_v"]])),
                   ("holdout2", FREQS, np.array([complex(*v) for v in new[k]["actual_AC_v"]])))
        sections = np.asarray(_sos_at_rate(row["fit"], rate))
        quantized = sections.astype(np.float32).astype(float)
        rows.append({**{name: row[name] for name in ("channel","mode","frequency_resistance_fraction","Q_resistance_fraction","rate_hz")},
                     "sections_float64": sections.tolist(), "sections_binary32": quantized.tolist(),
                     "float64": check_sections(sections,rate,targets), "binary32": check_sections(quantized,rate,targets)})
    counts = []
    for rate in RATES:
        group = [r for r in rows if r["rate_hz"]==rate]
        counts.append({"rate_hz":rate,"population":len(group),
                       "float64_stable":sum(r["float64"]["stable"] for r in group),
                       "float64_pass":sum(r["float64"]["two_holdouts_pass"] for r in group),
                       "binary32_stable":sum(r["binary32"]["stable"] for r in group),
                       "binary32_pass":sum(r["binary32"]["two_holdouts_pass"] for r in group)})
    return {"scope":"mathematical_higher_rate_direct_SOS_coefficient_precision_screen",
            "high_rate_fit_sha256":RATE_SHA,"holdout_sha256":HOLDOUT_SHA,"training_sha256":FIT_SHA,
            "limits_db_deg":LIMITS,"counts":counts,"rows":rows,
            "actual_resampling_qualified":False,"compiled_DSP_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__ == "__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
