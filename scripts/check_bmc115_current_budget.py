"""Necessary isolated source current budgets, not a fitted transistor law."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-11
PROBES=("i(vrail)","i(vemit)","i(vpnp)")
def ref(base,delta,pnp):
    return [-(12-base)/22000,-delta/1000,-pnp/1000]
def deck(base,coll,delta,pnp):
    return ["BMC115 isolated passive current budget","Vrail vp 0 12",f"Vbase base 0 {base}",
        f"Vcollector collector 0 {coll}",f"Vemit emit 0 {coll+delta}",f"Vpnp pc 0 {pnp}",
        "Rfeed vp base 22k","Rtail emit collector 1k","Rpnp pc 0 1k",".op",".end"]
def measure():
    rows=[]
    for base,coll,delta,pnp in itertools.product((.5,.65,.8),(.1,.5,1.),(-.01,0.,.002,.02,.2,.3),(0.,.25,.6)):
        w=ref(base,delta,pnp);a=spice(deck(base,coll,delta,pnp),PROBES)
        e=max(abs(x-y)for x,y in zip(w,a))
        tail=-a[1];feed=-a[0];collector=-a[2]
        rows.append({"forced_sink_base_v":base,"forced_sink_collector_v":coll,"forced_tail_delta_v":delta,"forced_pnp_collector_v":pnp,
            "expected_a":w,"actual_a":a,"error_a":e,"numeric_pass":e<=LIMIT,
            "necessary_graph_sum_possible_if_tail_equals_sum":2e-6-LIMIT<=tail<=2e-4+LIMIT,
            "necessary_feed_ge_pnp_collector_for_forward_currents":feed+LIMIT>=collector})
    return {"scope":"BMC115_22k_feed_1k_tail_and_1k_PNP_collector_source_current_budget",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_a":LIMIT,
        "outside_graph_sum_count":sum(not q["necessary_graph_sum_possible_if_tail_equals_sum"]for q in rows),
        "insufficient_base_feed_count":sum(not q["necessary_feed_ge_pnp_collector_for_forward_currents"]for q in rows),
        "actual_BJT_current_split_and_physical_tail_equality_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
