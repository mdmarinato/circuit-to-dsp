"""Independent finite-gain nodal solution of earlier forced diode-state receipt."""
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc082_rectifier_core import A,LIMIT
PRIOR_SHA="11513fa4bf84afe5ad80f2770dc18417a2e3e42410ff6d72e6e1fa75435af805"
def reference(v,drop):
    # Unknowns: rectifier inverting node m, first output o, half h,
    # mixer inverting node s, core output y, conducted current scaled by 100k.
    clamp=v>0
    matrix=np.array([[1.,1/A,0,0,0,0],
                     [0,0,0,1.,1/A,0],
                     [2.,0,-1.,0,0,1. if clamp else 0],
                     [-1.,0,2.,-1.,0,0 if clamp else -1.],
                     [0,0,-1.,1.5+100/330,-100/330,0],
                     [1.,-1.,0,0,0,0]if clamp else [0,1.,-1.,0,0,0]])
    rhs=np.array([0.,0.,v,0.,.5*v,drop])
    z=np.linalg.solve(matrix,rhs);z[-1]/=100000
    return z.tolist()
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc082-rectifier-core-972.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier exact receipt differs")
    rows=[]
    for q in json.loads(raw)["rows"]:
        w=reference(q["forced_coupled_node_v"],q["imposed_diode_drop_v"])
        err=max(abs(a-b)for a,b in zip(w,q["actual_v_and_a"]))
        rows.append({"forced_coupled_node_v":q["forced_coupled_node_v"],"imposed_diode_drop_v":q["imposed_diode_drop_v"],
                     "nominal_rail_v":q["nominal_rail_v"],"finite_expected_v_and_a":w,
                     "original_infinite_comparison_pass":q["numeric_pass"],"original_rail_refusal":q["necessary_rail_refusal"],
                     "max_finite_error_v_or_a":err,"finite_pass":err<=LIMIT})
    return {"scope":"BMC082_independent_finite_gain_replay_of_CP972_forced_states",
            "prior_sha256":PRIOR_SHA,"rows":rows,"finite_passes":sum(q["finite_pass"]for q in rows),
            "original_infinite_refusals":sum(not q["original_infinite_comparison_pass"]for q in rows),
            "original_rail_refusals":sum(q["original_rail_refusal"]for q in rows),"limit_v_or_a":LIMIT,
            "actual_TL074_and_diode_model_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
