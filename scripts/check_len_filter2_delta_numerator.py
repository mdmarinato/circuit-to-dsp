"""Keep numerator in delta coordinates rather than cancel large feedthrough.

Mathematical coefficient-only screen. Uses the same fixed section poles and
state scaling as CP426. The exact original numerator terms are transformed,
not removed, refitted or rounded to zero. Actual state arithmetic remains
unverified and prior ordinary/delta-output refusals remain recorded.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_discrete import response, compare, HOLDOUT_SHA
from scripts.check_len_filter2_output_fit import HOLDOUT, LIMITS
from scripts.check_len_filter2_fit_holdout import FIT_SHA,FREQS,key
from scripts.check_len_filter2_high_rate_fit import RATES
from scripts.check_len_filter2_delta_precision import delta_section, PRECISION_SHA

DELTA_SHA="acb3aa6a91199716f1bdc810c644ba5ff54fb4ff35fed94e12e688c983949513"


def section_numerator(row):
    b0,b1,b2,_,_,_=map(float,row)
    h,k,alpha,_,_,_=delta_section(row)
    d0=(b0+b1+b2)/(h*h)
    d1=(2*b0+b1)/h
    d2=b0/h
    values=[h,k,alpha,d0,d1,d2]
    if not all(math.isfinite(v) for v in values):raise ValueError("Nonfinite delta numerator.")
    # Existing scaled state updates are unchanged; output uses the current
    # state increment ds2 = h*x-k*s1-alpha*s2, not inferred cancellation:
    # y = d0*s1 + d1*s2 + d2*ds2.
    return values


def numerator_response(sections,frequency,rate):
    delta=np.expm1(2j*np.pi*np.asarray(frequency)/rate)
    y=np.ones(len(delta),complex)
    for h,k,alpha,d0,d1,d2 in sections:
        y *= (d0*h*h+d1*h*delta+d2*h*delta*delta)/(delta*delta+alpha*delta+h*k)
    return y


def stats(sections,rate,targets):
    radius=float(max(abs(p+1) for h,k,a,_,_,_ in sections for p in np.roots([1,a,h*k])))
    out={"maximum_pole_radius":radius,"stable":radius<1,"two_holdouts_pass":False}
    if out["stable"]:
        for name,grid,ref in targets:
            val=numerator_response(sections,grid,rate)
            if not np.isfinite(val).all() or min(abs(val))==0:
                out[name]={"pass":False,"reason":"Nonfinite or zero response."}
            else:
                out[name]=compare(val,ref)
        out["two_holdouts_pass"]=all(out[name]["pass"] for name,_,_ in targets)
    return out


def measure():
    def verified(name,sha):
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=sha:raise ValueError("Exact reference differs.")
        return json.loads(raw)
    sos=verified("len-filter2-high-rate-precision-425.json",PRECISION_SHA)
    delta=verified("len-filter2-delta-precision-426.json",DELTA_SHA)
    train=verified("len-filter2-output-fit-361.json",FIT_SHA)
    hold=verified("len-filter2-fit-holdout-362.json",HOLDOUT_SHA)
    old={key(v):v for v in train["sources"]};new={key(v):v for v in hold["rows"]}
    prior={(key(v),v["rate_hz"]):v for v in delta["rows"]}
    rows=[]
    for row in sos["rows"]:
        k=key(row);rate=row["rate_hz"]
        targets=(("holdout1",HOLDOUT,np.array([complex(*z) for z in old[k]["holdout_AC_v"]])),
                 ("holdout2",FREQS,np.array([complex(*z) for z in new[k]["actual_AC_v"]])))
        sections=np.array([section_numerator(s) for s in row["sections_float64"]])
        quantized=sections.astype(np.float32).astype(float)
        identity=max(float(np.max(abs(numerator_response(sections,grid,rate)/
                   response(row["sections_float64"],grid,rate)-1))) for _,grid,_ in targets)
        rows.append({**{name:row[name] for name in ("channel","mode","frequency_resistance_fraction","Q_resistance_fraction","rate_hz")},
                     "delta_numerator_float64":sections.tolist(),"delta_numerator_binary32":quantized.tolist(),
                     "float64_identity_relative_error":identity,
                     "float64":stats(sections,rate,targets),"binary32":stats(quantized,rate,targets),
                     "ordinary_binary32_pass":row["binary32"]["two_holdouts_pass"],
                     "prior_delta_binary32_pass":prior[(k,rate)]["binary32"]["two_holdouts_pass"]})
    counts=[]
    for rate in RATES:
        group=[r for r in rows if r["rate_hz"]==rate]
        counts.append({"rate_hz":rate,"population":len(group),
                       "numerator_float64_pass":sum(r["float64"]["two_holdouts_pass"] for r in group),
                       "numerator_binary32_pass":sum(r["binary32"]["two_holdouts_pass"] for r in group),
                       "prior_delta_binary32_pass":sum(r["prior_delta_binary32_pass"] for r in group),
                       "ordinary_binary32_pass":sum(r["ordinary_binary32_pass"] for r in group)})
    return {"scope":"mathematical_scaled_delta_numerator_coefficients_only",
            "precision_receipt_sha256":PRECISION_SHA,"delta_receipt_sha256":DELTA_SHA,
            "limits_db_deg":LIMITS,"counts":counts,"rows":rows,
            "original_refusals_retained":True,"actual_state_updates_qualified":False,
            "actual_resampling_qualified":False,"compiled_DSP_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
