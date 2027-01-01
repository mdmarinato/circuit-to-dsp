"""Open-both-diode passive limit for the refused single-winner cases."""
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
PRIOR_SHA="1b5146760768df46442aebc0a51ca87db5d86bde28f56158de6b48fb791748a0"
LIMIT=1e-9
def reference(kind,l):
    rail=-12 if kind=="HIGH"else 12
    n=rail*(1000+l)/(100000+1000+l)
    return [n,n*l/(1000+l)]
def deck(kind,l):
    rail=-12 if kind=="HIGH"else 12
    return ["BMC113 both selector diodes imposed open",f"Vrail rail 0 {rail}",
        "Rpull rail node 100k","Rseries node out 1k",f"Rload out 0 {l}",".op",".end"]
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc113-selector-states-1023.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier selector evidence differs")
    r=json.loads(raw);rows=[]
    for q in r["rows"]:
        if q["forward_current_condition"]:continue
        a,b=q["input_v"];kind=q["selector"];l=q["load_ohm"];high=kind=="HIGH"
        w=reference(kind,l);g=spice(deck(kind,l),("node","out"))
        err=max(abs(x-y)for x,y in zip(g,w))
        # Negative feedback errors imply the raw amps request reverse diode bias.
        consistent=all(v<g[0] if high else v>g[0]for v in (a,b))
        rows.append({"input_v":[a,b],"selector":kind,"load_ohm":l,"imposed_drop_v":q["imposed_drop_v"],
            "prior_required_forward_current_a":q["actual"][-1],"open_both_expected_v":w,"open_both_actual_v":g,
            "error_v":err,"numeric_pass":err<=LIMIT,"input_error_direction_consistent_with_both_open":consistent,
            "deviation_from_ideal_unloaded_selector_v":abs(g[1]-(max(a,b)if high else min(a,b)))})
    return {"scope":"BMC113_passive_both_diodes_open_limit_of_prior_reverse_current_refusals",
        "prior_sha256":PRIOR_SHA,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "open_error_direction_cases":sum(q["input_error_direction_consistent_with_both_open"]for q in rows),
        "prior_functional_refusals_retained":len(rows),"actual_amp_saturated_voltage_and_diode_leakage_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
