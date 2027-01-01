"""Bounded family candidate gate diode divider under forced comparator output."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc080_diode_columns import GRAPH
LIMIT=1e-8
def solve(v,r,leak,graph):
    for a,b in zip(graph,graph[1:]):
        i0,i1=a["current_a"],b["current_a"];v0,v1=a["typical_forward_v"],b["typical_forward_v"]
        slope=(v1-v0)/(i1-i0);offset=v0-slope*i0
        i=(v-offset+100000*leak)/(r+100000+slope)
        if i0<=i<=i1:return i,offset,slope,100000*(i-leak)
    return None
def deck(v,r,leak,offset,slope):
    return ["BMC116 forced comparator gate forward graph",f"Vraw raw 0 {v}",f"Rseries raw a {r}",
            f"Rd a b {slope}",f"Vdrop b gate {offset}","Rbus gate 0 100k",f"Ileak gate 0 {leak}",".op",".end"]
def measure():
    raw=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(raw).hexdigest()!=GRAPH:raise ValueError("Candidate graph differs")
    graph=json.loads(raw)["diode_family_typical_low_current_graph"]
    rows=[]
    for v,r,leak in itertools.product((0.,.3,1.,3.,5.,7.,9.,11.,13.,15.),(220000.,270000.),(-1e-6,0.,1e-6)):
        q=solve(v,r,leak,graph)
        row={"forced_comparator_v":v,"source_gate_series_ohm":r,"imposed_pin_sink_a":leak}
        if q is None:row.update(status="refused_graph_domain",numeric_pass=False)
        else:
            i,offset,slope,w=q
            a=spice(deck(v,r,leak,offset,slope),("gate",))[0];err=abs(a-w)
            row.update(status="measured",candidate_forward_current_a=i,actual_gate_v=a,expected_gate_v=w,
                       error_v=err,numeric_pass=err<=LIMIT,GPIO_high_at_5v=a>=2 and a<=5,MCLR_high_at_5v=a>=4 and a<=5)
        rows.append(row)
    tested=[q for q in rows if q["status"]=="measured"]
    return {"scope":"BMC116_gate_divider_with_bounded_candidate_forward_graph_and_forced_comparator",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"domain_refusals":len(rows)-len(tested),
        "candidate_GPIO_high_count":sum(q["GPIO_high_at_5v"]for q in tested),"candidate_MCLR_high_count":sum(q["MCLR_high_at_5v"]for q in tested),
        "actual_TL074_comparator_recovery_diode_and_PIC_config_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
