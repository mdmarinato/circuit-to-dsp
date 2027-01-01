"""Separate stricter ngspice solver replay of the original numerical refusal."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import deck,run,reference,LIMIT

PRIOR="6d349ede6755b009b09f5c7cb3c86f0b8a1c9635620c49b45608bb11cacfd5ff"
OPTIONS=".options reltol=1e-10 abstol=1e-14 vntol=1e-10"


def independent(row):
    with mp.workdps(60):
        q=lambda v:mp.mpf(str(v))
        rail=q(row["rail_v"]);fs,fc=map(q,row["electrical_fractions"])
        main,cv=map(q,row["forced_main_and_cv_v"]);rs=q(row["main_source_ohm"])
        loads=list(map(q,row["receiver_loads_ohm"]));A=mp.mpf(100000000);R=mp.mpf(100000)
        t1=R*fs*(1-fs);t2=R*fc*(1-fc)
        # Solve the two wipers and actual finite-gain virtual node together.
        # Independent high-precision modified nodal equations via a dense solve.
        matrix=mp.matrix([[1,0,-t1/(R+t1)],[0,1,-t2/(R+t2)],[1,1,-(A+3)]])
        w1,w2,z=mp.lu_solve(matrix,mp.matrix([rail*fs*R/(R+t1),cv*fc*R/(R+t2),0]))
        first=-A*z;s1=-A/(A+2)*first;s2=2*A/(A+2)*s1
        mainbuf=A/(1+A)*main*R/(R+rs)
        plus=[]
        minus=[]
        for s in (s1,s2):
            y=-A*(s+mainbuf)/(A+3);plus.append(-A*y/(A+2))
            minus.append(A*(mainbuf-s)/(A+2))
        raw=plus+minus
        return [float(v)for v in [w1,w2,first,s1,s2,mainbuf]+raw+[v*l/(l+1000)for v,l in zip(raw,loads)]]


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc041-four-outputs-786.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior finite reference differs")
    previous=json.loads(raw);eligible=[(i,r)for i,r in enumerate(previous["rows"])if "pass_all"in r]
    failed=[(i,r)for i,r in eligible if not r["pass_all"]]
    if len(failed)!=1:raise ValueError("Original refusal denominator changed")
    controls=[(i,r)for i,r in eligible if r["pass_all"]and r["rail_v"]==15 and r["electrical_fractions"]==[.25,.25]]
    selected=failed+controls
    rows=[]
    for i,row in selected:
        lines=deck(row["rail_v"],row["electrical_fractions"],row["forced_main_and_cv_v"],row["main_source_ohm"],row["receiver_loads_ohm"])
        # No component or source changes; only explicit tighter solver options.
        tighter=run(lines[:-2]+[OPTIONS]+lines[-2:])
        want=independent(row);err=max(abs(a-b)for a,b in zip(tighter,want))
        original_error=max(abs(a-b)for a,b in zip(row["actual"],want))
        oracle_delta=max(abs(a-b)for a,b in zip(row["expected"],want))
        rows.append({"prior_row_index":i,"original_pass":row["pass_all"],"original_error_vs_high_precision_v":original_error,
                     "original_oracle_delta_v":oracle_delta,"tighter_actual":tighter,"high_precision_expected":want,
                     "max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC041_stricter_solver_only_recheck_with_independent_60digit_nodal_oracle",
            "prior_receipt_sha256":PRIOR,"solver_options":OPTIONS,"limit_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"prior_rail_refusals_retained":previous["rail_refusals"],
            "original_numerical_refusal_retained":True,
            "original_refusal_recovered_in_separate_solver":rows[0]["pass"],
            "actual_TL074_TL072_and_headroom_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
