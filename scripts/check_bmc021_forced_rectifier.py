"""Isolated BMC021 forced precision rectifier states and signed recombiner."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned

INPUTS=(-5.,-1.,-.01,0.,.01,1.,5.)
VF=(.4,.6,.8)
A=1e6
LIMIT=3e-5
PROBES=("rectminus","raw","rect","combminus","combine")

def reference(v,drop):
    if v==0:return None
    rect=max(-v,0.)
    raw=rect+drop if v<0 else -drop
    return [0.,raw,rect,0.,-abs(v)]

def deck(v,drop,mutant=False):
    if v==0:raise ValueError("Original zero-branch state is not forced")
    return ["BMC021 forced original precision rectifier branch",
            f"Vinput sum 0 {v}","Rrect sum rectminus 100k",
            "Rrectfb "+("raw"if mutant else "rect")+" rectminus 100k",
            f"Erect raw 0 0 rectminus {A}",
            f"Vconduct raw rect {drop}"if v<0 else f"Vbypass rectminus raw {drop}",
            "Rcombrect rect combminus 100k","Rcombdirect sum combminus 200k","Rcombfb combine combminus 200k",
            f"Ecomb combine 0 0 combminus {A}",".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure(directory):
    d=pinned(directory);rows=[]
    for v,drop in itertools.product(INPUTS,VF):
        want=reference(v,drop)
        row={"forced_input_v":v,"hypothetical_conducting_drop_v":drop}
        if want is None:row.update(status="refused_exact_zero_branch_selection")
        else:
            got=run(deck(v,drop));err=max(abs(a-b)for a,b in zip(got,want))
            row.update(status="forced_rectifier_active"if v<0 else "forced_bypass",actual=got,expected=want,max_error_v=err,numeric_pass=err<=LIMIT)
        rows.append(row)
    a=run(deck(-1.,.6,mutant=True));err=abs(a[-1]-reference(-1.,.6)[-1])
    if err<=LIMIT:raise ValueError("Pre-diode feedback mutation escaped")
    tested=[q for q in rows if "numeric_pass"in q]
    return {"scope":"BMC021_original_visible_precision_rectifier_forced_branch_and_negative_absolute_recombiner",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"tested":len(tested),
            "passes":sum(r["numeric_pass"]for r in tested),"zero_branch_refusals":len(rows)-len(tested),"limit_v":LIMIT,
            "wrong_feedback_error_v":err,"hypothetical_forced_drops_not_device_models":True,
            "actual_diodes_or_opamp_dynamics_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
