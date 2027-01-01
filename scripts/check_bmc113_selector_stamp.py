"""Alternative equivalent finite-gain clamp stamp, preserve original missing DC cases."""
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_generic_selector import A,RAIL,LIMIT,reference,deck,spice,PROBES
PRIOR_SHA="f4e62f7aa03e4425b2cefb42911d8e5ca7b76f9d9bdfa24c199f2173e4e8e2dc"
def alternate(a,b,kind,l):
    lines=[]
    for line in deck(a,b,kind,l):
        if line.startswith(("Ba ","Bb ")):
            label=line[1]
            lines.extend([f"G{label} 0 internal{label} {label} node 1",
                f"Rgain{label} internal{label} 0 {A}",
                f"B{label} raw{label} 0 V=min(max(v(internal{label}),-{RAIL}),{RAIL})"])
        else:lines.append(line)
    return lines
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc113-generic-selector-1029.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Previous selector receipt differs")
    prior=json.loads(raw);rows=[]
    for q in prior["rows"]:
        a,b=q["input_v"];kind=q["selector"];l=q["load_ohm"];w=reference(a,b,kind,l)
        try:g=spice(alternate(a,b,kind,l),PROBES)
        except subprocess.CalledProcessError as exc:
            if "Missing exact real DC point"not in exc.stderr:raise
            rows.append({"input_v":[a,b],"selector":kind,"load_ohm":l,"original_status":q["status"],
                "actual_v":None,"expected_v":w,"alternate_pass":False,"status":"missing_exact_real_DC_point"})
            continue
        err=max(abs(x-y)for x,y in zip(g,w))
        rows.append({"input_v":[a,b],"selector":kind,"load_ohm":l,"original_status":q["status"],
            "actual_v":g,"expected_v":w,"error_v":err,"alternate_pass":err<=LIMIT,"status":"measured"})
    return {"scope":"BMC113_equivalent_memoryless_selector_stamps_numeric_diagnostic",
        "prior_sha256":PRIOR_SHA,"rows":rows,"alternate_passes":sum(q["alternate_pass"]for q in rows),
        "original_missing_refusals_retained":sum(q["original_status"]!="measured"for q in rows),
        "original_missing_recovered_separately":sum(q["original_status"]!="measured"and q["alternate_pass"]for q in rows),
        "alternate_missing_points":sum(q["status"]!="measured"for q in rows),"limit_v":LIMIT,
        "actual_fitted_amp_and_diode_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
