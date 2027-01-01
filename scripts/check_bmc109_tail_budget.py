"""Forced emitter voltage at original 22k tail with archived control outputs."""
import json
import itertools
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
PRIOR_SHA="7e2e6b8b0c0419f0cfd42cca5f909a532faabb3dc09bdb20659763a5a8825dff"
EMITTERS=(-.55,-.65,-.75)
LIMIT=1e-10
def reference(emitter,ctrl):return (emitter-ctrl)/22000
def deck(emitter,ctrl):
    return ["BMC109 forced emitter and control endpoint",f"Vem emit 0 {emitter}",f"Vctrl ctrl 0 {ctrl}",
        "Rtail emit ctrl 22k",".op",".end"]
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc109-loaded-control-1006.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Prior control evidence differs")
    prior=json.loads(raw);rows=[];checks=[]
    for q,e in itertools.product(prior["rows"],EMITTERS):
        ctrl=q["actual_v"][1];i=reference(e,ctrl)
        row={"rail_v":q["rail_v"],"cv_v":q["cv_v"],"gain_fraction":q["gain_fraction"],"cv_fraction":q["cv_fraction"],
            "prior_control_output_v":ctrl,"forced_emitter_v":e,"expected_current_a":i,
            "forward_tail_current_condition":i>0,"prior_rail_refusal":q["necessary_rail_refusal"]}
        if q["gain_fraction"]in (0.,1.)and q["cv_fraction"]in (0.,1.):
            g=-spice(deck(e,ctrl),("i(vem)",))[0]
            row["spice_current_a"]=g;row["numeric_pass"]=abs(g-i)<=LIMIT;checks.append(row["numeric_pass"])
        rows.append(row)
    return {"scope":"BMC109_original_22k_tail_budget_with_forced_emitter_and_archived_control_voltage",
        "prior_sha256":PRIOR_SHA,"rows":rows,"spice_cases":len(checks),"spice_passes":sum(checks),"limit_a":LIMIT,
        "nonpositive_tail_condition_count":sum(not q["forward_tail_current_condition"]for q in rows),
        "prior_rail_refusal_count":sum(q["prior_rail_refusal"]for q in rows),
        "actual_emitter_voltage_and_transistor_operating_point_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
