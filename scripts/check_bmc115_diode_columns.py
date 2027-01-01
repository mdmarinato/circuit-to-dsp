"""Source seven-junction columns with bounded candidate graph and forced currents."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc080_diode_columns import segment,deck as parent_deck,run,GRAPH,V_LIMIT,I_LIMIT
CURRENTS=(-1e-6,0.,1e-6,2.5e-6,6.5e-6,12e-6,35e-6,80e-6,110e-6)
def deck(currents,segments,mutant=False):
    return [line.replace(" .1u"," .01u")for line in parent_deck(currents,segments,mutant=mutant)]
def measure():
    path=ROOT/"database/source-revision-audits"
    raw=(path/"len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(raw).hexdigest()!=GRAPH:raise ValueError("Candidate graph differs")
    graph=json.loads(raw)["diode_family_typical_low_current_graph"]
    rows=[]
    for c in itertools.product(CURRENTS,repeat=2):
        s=[segment(v,graph)for v in c]
        row={"forced_column_currents_a":c,"domains":[q["status"]for q in s]}
        if not all(q["status"]=="conditional_graph_segment"for q in s):
            row["numeric_pass"]=False;row["status"]="refused_domain"
        else:
            w=[*s[0]["expected_nodes_v"],*s[1]["expected_nodes_v"]]
            a=run(deck(c,s));v_err=max(abs(x-y)for x,y in zip(w,a[:14]))
            i_err=max(abs(x-y)for x,y in zip(c,a[14:]))
            row.update({"expected_v":w,"actual_v":a[:14],"actual_currents_a":a[14:],"voltage_error_v":v_err,
                      "current_error_a":i_err,"numeric_pass":v_err<=V_LIMIT and i_err<=I_LIMIT,"status":"measured"})
        rows.append(row)
    return {"scope":"BMC115_two_seven_diode_columns_with_existing_pinned_family_typical_graph",
       "candidate_graph_sha256":GRAPH,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),
       "domain_refusals":sum(q["status"]=="refused_domain"for q in rows),"voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,
       "installed_1N4148_and_actual_BJT_bias_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
