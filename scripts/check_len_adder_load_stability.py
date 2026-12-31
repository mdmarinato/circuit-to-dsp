"""Fail closed on unstable continuous load corrections before DSP generation.

An AC impedance fit may be accurate on measured frequencies yet create an
unstable transfer when algebraically composed with a different load. Do not
suppress a tiny leading coefficient or cancel a positive pole. At the exact
baseline the correction is the identity.
"""
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import LOADS

AUDITS=ROOT/"database/source-revision-audits"


def load_transfer(zfit,baseline_ohm,load_ohm):
    for r in (baseline_ohm,load_ohm):
        if type(r) not in (int,float) or not math.isfinite(r) or r<=0:
            raise ValueError("Require explicit finite positive load.")
    if zfit.get("status")!="fit":raise ValueError("Impedance fit was refused.")
    b=np.asarray(zfit["numerator"],dtype=float);a=np.asarray(zfit["denominator"],dtype=float)
    if (b.ndim!=1 or a.ndim!=1 or not len(b) or not len(a)
            or not np.isfinite(b).all() or not np.isfinite(a).all() or a[0]!=1
            or b[-1]==0 or a[-1]==0):
        raise ValueError("Invalid impedance polynomial.")
    delta=1/load_ohm-1/baseline_ohm
    if delta==0:return {"status":"identity","numerator":[1.],"denominator":[1.],"normalized_poles":[]}
    den=np.pad(a,(0,max(0,len(b)-len(a))))+delta*np.pad(b,(0,max(0,len(a)-len(b))))
    # Trim exact zero only; a tiny nonzero coefficient may create an unstable pole.
    den=np.trim_zeros(den,"b")
    if not len(den) or abs(den[0])<1e-12 or not np.isfinite(den).all():
        return {"status":"singular"}
    p=np.polynomial.polynomial.polyroots(den)
    if not np.isfinite(p).all():return {"status":"nonfinite_poles"}
    status="stable" if len(p)==len(den)-1 and np.all(p.real<0) else "unstable"
    return {"status":status,"numerator":(a/den[0]).tolist(),"denominator":(den/den[0]).tolist(),
            "normalized_poles":[[float(v.real),float(v.imag)] for v in p]}


def measure():
    fits=[r for r in json.loads((AUDITS/"len-adder-impedance-fit-214.json").read_text())["results"] if r["holdout_pass"]]
    pairs=set()
    for name,key in (("len-adder-loading-210.json","boundaries"),("len-adder-output-loading-212.json","heldout_loads_ohm"),
                     ("len-adder-output-stress-213.json","stress_loads_ohm"),("len-adder-combined-boundary-215.json","boundaries")):
        for row in json.loads((AUDITS/name).read_text())[key]:
            pairs.add(tuple(row[-2:]))
    load_grid={i:sorted({x[i-1] for x in pairs}|{LOADS[i-1]}) for i in (1,2)}
    rows=[]
    for r in fits:
        side=r["output"]
        for load in load_grid[side]:
            result=load_transfer(r["fit"],LOADS[side-1],load)
            rows.append({"rail_v":r["rail_v"],"output":side,"numerator_order":r["numerator_order"],
                         "denominator_order":r["denominator_order"],"load_ohm":load,"baseline_ohm":LOADS[side-1],
                         "correction":result,"eligible_for_discrete_study":result["status"] in ("stable","identity")})
    return {"scope":"continuous_load_correction_stability_audit_not_DSP",
            "load_grid":load_grid,"cases":len(rows),"results":rows,
            "stable_or_identity":sum(r["eligible_for_discrete_study"] for r in rows),
            "unstable_or_refused":sum(not r["eligible_for_discrete_study"] for r in rows),
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),indent=2,allow_nan=False))
