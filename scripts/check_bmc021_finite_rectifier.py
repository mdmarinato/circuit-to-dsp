"""Independent finite-gain rectifier linear equations, preserve ideal refusals."""
import argparse
import itertools
import json
import sys
from decimal import Decimal,localcontext
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned
from scripts.check_bmc021_forced_rectifier import deck,run,A,LIMIT,reference
PRIOR="3ae651605ae681a2e978e9eb2f9ae2bfc32944feea76975a84de6445d9864f50"
FINITE_LIMIT=1e-10
HOLDOUT_V=(-4.2,-2.3,-.2,.2,2.3,4.2)
HOLDOUT_D=(.45,.55,.72)

def oracle(v,drop):
    if v==0:raise ValueError("Zero diode state remains refused")
    with localcontext()as ctx:
        ctx.prec=60
        x,t,a=map(lambda n:Decimal(str(n)),(v,drop,A))
        if x<0:
            m=(x-t)/(a+2);r=2*m-x;n=(2*r+x)/(a+4)
        else:
            m=t/(a+1);n=(m+x)/(a+3);r=(m+n)/2
        raw=-a*m;out=-a*n
        # Imposed forward branch current, not a diode I/V measurement.
        current=(2*r-m-n)/Decimal(100000) if x<0 else (x+r-2*m)/Decimal(100000)
        return [float(q)for q in (m,raw,r,n,out)],float(current)

def measure(directory):
    d=pinned(directory)
    raw=(ROOT/"database/source-revision-audits/bmc021-forced-rectifier-843.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Original forced-branch receipt differs")
    prior=json.loads(raw);rows=[]
    for q in prior["rows"]:
        if "actual"not in q:continue
        v=q["forced_input_v"];drop=q["hypothetical_conducting_drop_v"];want,current=oracle(v,drop)
        diff=max(abs(a-b)for a,b in zip(q["actual"],want))
        rows.append({"previous_case":True,"input_v":v,"imposed_drop_v":drop,"expected_finite":want,"actual":q["actual"],
                     "imposed_forward_current_a":current,"finite_error_v":diff,"finite_pass":diff<=FINITE_LIMIT,
                     "original_ideal_pass":q["numeric_pass"]})
    for v,drop in itertools.product(HOLDOUT_V,HOLDOUT_D):
        want,current=oracle(v,drop);got=run(deck(v,drop));err=max(abs(a-b)for a,b in zip(got,want))
        ideal_error=max(abs(a-b)for a,b in zip(got,reference(v,drop)))
        rows.append({"previous_case":False,"input_v":v,"imposed_drop_v":drop,"expected_finite":want,"actual":got,
                     "imposed_forward_current_a":current,"finite_error_v":err,"finite_pass":err<=FINITE_LIMIT,
                     "original_ideal_limit_holdout_pass":ideal_error<=LIMIT,"ideal_error_v":ideal_error})
    return {"scope":"BMC021_independent_60_digit_finite_gain_forced_rectifier_oracle",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"prior_receipt_sha256":PRIOR,"rows":rows,
            "finite_limit_v":FINITE_LIMIT,"finite_passes":sum(q["finite_pass"]for q in rows),
            "original_ideal_refusals_retained":sum(not q["original_ideal_pass"]for q in rows if q["previous_case"]),
            "zero_branch_refusals_retained":prior["zero_branch_refusals"],
            "holdout_ideal_refusals":sum(not q["original_ideal_limit_holdout_pass"]for q in rows if not q["previous_case"]),
            "all_imposed_branch_currents_forward":all(q["imposed_forward_current_a"]>0 for q in rows),
            "actual_diode_IV_or_amplifier_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
