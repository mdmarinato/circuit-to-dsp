"""Re-solve only adjacent in-domain forward segments, preserving original refusals."""
import argparse
import bisect
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc082_candidate_diode import diode_graph,model_bytes,translate_linear_poly,TL074_SHA,deck,spice,PROBES,V_LIMIT,I_LIMIT,SEGMENT_LIMIT
PRIOR="a8d59f0e44546dc62b2a36df7bd01540f97c1f3d40173c214564b9b7964e4ef5"
def measure(directory,diode):
    raw=(ROOT/"database/source-revision-audits/bmc082-candidate-diode-976.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact prior differs")
    old=json.loads(raw);graph=diode_graph(diode);currents=[q["current_a"]for q in graph]
    model=translate_linear_poly(model_bytes(directory/"TL074.301",TL074_SHA));rows=[]
    for q in old["rows"]:
        if q.get("candidate_pass")is not False:continue
        v,rail,j=q["forced_coupled_v"],q["nominal_rail_v"],q["selected_segment"]
        current=q["actual_v_and_a"][-1]
        row={"forced_coupled_v":v,"nominal_rail_v":rail,"original_segment":j,"original_current_a":current}
        if current<currents[0]or current>currents[-1]:row.update(status="refused_outside_graph")
        else:
            new=min(bisect.bisect_right(currents,current)-1,len(currents)-2)
            if abs(new-j)!=1:row.update(status="refused_nonadjacent")
            else:
                lo,hi=graph[new:new+2]
                slope=(hi["typical_forward_v"]-lo["typical_forward_v"])/(hi["current_a"]-lo["current_a"])
                intercept=lo["typical_forward_v"]-slope*lo["current_a"]
                got=spice(deck(v,slope,intercept,rail,model),PROBES)
                want=q["expected_v_and_a"];within=lo["current_a"]-SEGMENT_LIMIT<=got[-1]<=hi["current_a"]+SEGMENT_LIMIT
                verr=abs(got[4]-want[4]);ierr=abs(got[-1]-want[-1])
                passed=within and verr<=V_LIMIT and ierr<=I_LIMIT
                row.update(status="recovered_conditional"if passed else "refused_adjacent_recheck",adjacent_segment=new,
                           actual_v_and_a=got,original_expected_v_and_a=want,within_graph_segment=within,
                           output_error_v=verr,current_error_a=ierr)
        rows.append(row)
    return {"scope":"BMC082_adjacent_in_domain_diode_segment_recheck_no_extrapolation",
            "prior_sha256":PRIOR,"rows":rows,"recovered":sum(q["status"]=="recovered_conditional"for q in rows),
            "original_segment_refusals_retained":old["segment_refusals"],"original_graph_domain_refusals_retained":old["graph_domain_refusals"],
            "original_rail_refusals_retained":old["rail_refusals"],"voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,
            "segment_tolerance_a":SEGMENT_LIMIT,"actual_diode_switching_and_device_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
