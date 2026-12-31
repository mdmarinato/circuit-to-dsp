"""Mathematical scaled delta-operator state realization precision screen.

For each admitted fixed SOS, delta=z-1. Preserve exact rational transfer in
float64, then quantize only the delta state coefficients to binary32. This
is not an actual state update, compiled stream, resampler or physical proof.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
import math
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_discrete import response, compare, HOLDOUT_SHA
from scripts.check_len_filter2_output_fit import HOLDOUT, LIMITS
from scripts.check_len_filter2_fit_holdout import FIT_SHA, FREQS, key
from scripts.check_len_filter2_high_rate_fit import RATES

PRECISION_SHA = "e74285cc384efe93c30a7484404e0bd3d8a23ebe812dba5ca6f649b63299a789"


def delta_section(section):
    b0,b1,b2,a0,a1,a2 = map(float,section)
    if a0 != 1:
        raise ValueError("Require normalized SOS.")
    alpha = 2 + a1
    beta = 1 + a1 + a2
    if not (alpha > 0 and beta > 0):
        raise ValueError("Positive delta parameters required.")
    # Fixed similarity transform. The input and two state values remain
    # scaled instead of storing large near-unit direct-form accumulators.
    h = math.sqrt(beta)
    k = beta/h
    c1 = ((b0+b1+b2)-b0*beta)/beta
    c2 = ((2*b0+b1)-b0*alpha)/h
    # State update: s1' = s1 + h*s2;
    # s2' = s2 + h*x - k*s1 - alpha*s2; y = b0*x+c1*s1+c2*s2.
    values = [h,k,alpha,b0,c1,c2]
    if not all(math.isfinite(v) for v in values): raise ValueError("Nonfinite delta realization.")
    return values


def delta_response(sections, frequency, rate):
    delta = np.expm1(2j*np.pi*np.asarray(frequency)/rate)
    result = np.ones(len(delta), complex)
    for h,k,alpha,d,c1,c2 in sections:
        denom = delta*delta+alpha*delta+h*k
        result *= d+(c1*h*h+c2*h*delta)/denom
    return result


def stats(sections, rate, targets):
    radius = float(max(abs(p+1) for h,k,alpha,_,_,_ in sections for p in np.roots([1,alpha,h*k])))
    out = {"maximum_pole_radius": radius, "stable": radius < 1, "two_holdouts_pass": False}
    if out["stable"]:
        for name, grid, ref in targets:
            value = delta_response(sections, grid, rate)
            if not np.isfinite(value).all() or min(abs(value)) == 0:
                out[name] = {"pass":False,"reason":"Nonfinite or zero response."}
            else:
                out[name] = compare(value,ref)
        out["two_holdouts_pass"] = all(out[name]["pass"] for name,_,_ in targets)
    return out


def measure():
    def verified(name,sha):
        raw = (ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=sha: raise ValueError("Exact reference differs.")
        return json.loads(raw)
    prior=verified("len-filter2-high-rate-precision-425.json",PRECISION_SHA)
    train=verified("len-filter2-output-fit-361.json",FIT_SHA)
    hold=verified("len-filter2-fit-holdout-362.json",HOLDOUT_SHA)
    old={key(v):v for v in train["sources"]};new={key(v):v for v in hold["rows"]}
    rows=[]
    for row in prior["rows"]:
        rate=row["rate_hz"];k=key(row)
        targets=(("holdout1",HOLDOUT,np.array([complex(*z) for z in old[k]["holdout_AC_v"]])),
                 ("holdout2",FREQS,np.array([complex(*z) for z in new[k]["actual_AC_v"]])))
        sections=np.asarray([delta_section(s) for s in row["sections_float64"]])
        quantized=sections.astype(np.float32).astype(float)
        identity=max(float(np.max(abs(delta_response(sections,grid,rate)/
                    response(row["sections_float64"],grid,rate)-1))) for _,grid,_ in targets)
        rows.append({**{name:row[name] for name in ("channel","mode","frequency_resistance_fraction","Q_resistance_fraction","rate_hz")},
                     "delta_sections_float64":sections.tolist(),"delta_sections_binary32":quantized.tolist(),
                     "float64_identity_relative_error":identity,
                     "float64":stats(sections,rate,targets),"binary32":stats(quantized,rate,targets),
                     "ordinary_binary32_pass":row["binary32"]["two_holdouts_pass"]})
    counts=[]
    for rate in RATES:
        group=[r for r in rows if r["rate_hz"]==rate]
        counts.append({"rate_hz":rate,"population":len(group),
                       "delta_float64_pass":sum(r["float64"]["two_holdouts_pass"] for r in group),
                       "delta_binary32_pass":sum(r["binary32"]["two_holdouts_pass"] for r in group),
                       "ordinary_binary32_pass":sum(r["ordinary_binary32_pass"] for r in group)})
    return {"scope":"mathematical_scaled_delta_state_coefficients_only", "precision_receipt_sha256":PRECISION_SHA,
            "input_reference_sha256":{"train":FIT_SHA,"holdout":HOLDOUT_SHA},"limits_db_deg":LIMITS,
            "counts":counts,"rows":rows,"original_binary32_refusals_retained":True,
            "actual_state_updates_qualified":False,"actual_resampling_qualified":False,
            "compiled_DSP_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
