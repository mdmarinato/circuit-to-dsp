"""Freeze the second independent guard-aware common-rate/horizon plan."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_adaptive_rate as adaptive
from scripts import check_native_holdout_tail as tail
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct

VALUES=(
    ("rc_low",68000.,None,100e-9),("rc_middle",6800.,None,12e-9),
    ("rc_high",820.,None,10e-9),("rc_slow",150000.,None,1e-6),
    ("rlc_low_broad",330.,.39,12e-6),("rlc_low_moderate",82.,.39,12e-6),("rlc_low_narrow",15.,.39,12e-6),
    ("rlc_middle_broad",560.,.047,150e-9),("rlc_middle_moderate",180.,.047,150e-9),("rlc_middle_narrow",39.,.047,150e-9),
    ("rlc_high_broad",1500.,.0068,11e-9),("rlc_high_moderate",300.,.0068,11e-9),("rlc_high_narrow",68.,.0068,11e-9),
)
HORIZONS=(8192,16384,32768)


def population():
    return [rates.Network("holdout2_"+name,0,r,l,c,(0,None if l is None else 0,0)) for name,r,l,c in VALUES]


def horizon(rho,factor):
    if not math.isfinite(rho) or rho<0 or rho>=1 or factor not in direct.FACTORS:
        raise ValueError("Finite stable physical pole and frozen factor required.")
    estimate=320 if rho==0 else math.ceil(math.log(1e-14)/math.log(rho)/factor)+320
    return {"pole_max":rho,"estimated_samples":estimate,
            "selected_samples":next((n for n in HORIZONS if n>=estimate),HORIZONS[-1]),
            "estimate_exceeds_cap":estimate>HORIZONS[-1]}


def select_feasible(rows,outputs):
    if [(r["rate"],r["mode"]) for r in rows]!=list(adaptive.PAIRS) or any(set(r["outputs"])!=set(outputs) for r in rows):
        raise ValueError("Complete ordered candidate population required.")
    for row in rows:
        for v in row["outputs"].values():
            if v["feasible"]!=bool(v["nominal_eligible"] and v["physical_guard"]):
                raise ValueError("Guard/nominal intersection changed.")
        if row["common_feasible"]!=all(v["feasible"] for v in row["outputs"].values()):
            raise ValueError("Common feasibility witness changed.")
    selected=next((r for r in rows if r["common_feasible"]),None)
    minima={o:next(([r["rate"],r["mode"]] for r in rows if r["outputs"][o]["feasible"]),None) for o in outputs}
    if selected is None:return None,minima,None
    rate,mode=selected["rate"],selected["mode"]
    rho=max(r["pole_max"] for r in selected["outputs"].values())
    return [rate,mode],minima,horizon(rho,rate//48000)


def ref_hashes(ref):
    f,refs,ratios=ref
    return {"frequency_sha256":direct.trace_hash(f),
            "nominal_sha256":{o:sha256(np.asarray(v,dtype="<c16").tobytes()).hexdigest() for o,v in refs.items()},
            "reference_ratios":ratios}


def plan(case):
    baseline=rates.evaluate_network(case)
    if baseline["status"]!="measured":
        raise ValueError("Incomplete independent mapping reference.")
    nominal,ref=adaptive.plan(case,baseline)
    guard=tail.feasibility(case,nominal)
    selection,minima,settle=select_feasible(guard["candidates"],case.outputs)
    if selection!=guard["first_feasible"]:raise ValueError("Independent feasibility witness differs.")
    return {"network":case.name,"status":"selected" if selection else "prediction_refused",
            "baseline":baseline,"nominal":nominal,"physical":guard,
            "selection":selection,"feasible_scalar_minimum":minima,"horizon":settle,
            "reference":ref_hashes(ref)}


def run():
    rows=[]
    for case in population():
        try:row=plan(case)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError,KeyError) as exc:
            row={"network":case.name,"status":"blocked","reason":str(exc),"selection":None}
        rows.append(row)
    return {"scope":"second independent guard/nominal intersection and bounded modal horizon; no compiled measurement",
            "status":"measured" if all(r["status"] in ("selected","prediction_refused") for r in rows) else "incomplete",
            "networks":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=run();a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result["status"],"selected",sum(r["status"]=="selected" for r in result["networks"]))
    raise SystemExit(0 if result["status"]=="measured" else 1)
