"""Bounded onsemi typical diode curve and translated TL074 core, not installed devices."""
import argparse
import bisect
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_len_mixer2_detector_evidence import diode_graph,DIODE_SHA
from scripts.check_bmc082_rectifier_core import DRIVES,RAILS,PROBES,spice,A
V_LIMIT=.001
I_LIMIT=.1e-6
SEGMENT_LIMIT=1e-11
def reference(v,r,b):
    clamp=v>0
    matrix=np.array([[1.,1/A,0,0,0,0],[0,0,0,1.,1/A,0],
                     [2.,0,-1.,0,0,1. if clamp else 0],[-1.,0,2.,-1.,0,0 if clamp else -1.],
                     [0,0,-1.,1.5+100/330,-100/330,0],
                     [1.,-1.,0,0,0,-r/100000]if clamp else [0,1.,-1.,0,0,-r/100000]])
    z=np.linalg.solve(matrix,np.array([0.,0.,v,0.,.5*v,b]));z[-1]/=100000
    return z.tolist()
def deck(v,r,b,rail,model):
    lines=["BMC082 forced selected diode segment with candidate TL074",f"Vin coupled 0 {v}",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
           "Rin coupled minus 100k","Rfb minus half 100k","Xrect 0 minus vp vn rectop TL074",
           "Rhalf half summinus 100k","Rdry coupled summinus 200k","Rmixfb rectified summinus 330k","Xsum 0 summinus vp vn rectified TL074"]
    a,k=("minus","rectop")if v>0 else("rectop","half")
    lines += [f"Von {a} diode_mid {b:.17g}",f"Rsegment diode_mid {k} {r:.17g}"]
    return lines+model.strip().splitlines()+[".op",".end"]
def measure(directory,diode):
    graph=diode_graph(diode);currents=[q["current_a"]for q in graph]
    model=translate_linear_poly(model_bytes(directory/"TL074.301",TL074_SHA));rows=[]
    for v,rail in itertools.product(DRIVES,RAILS):
        current=v/100000 if v>0 else -2*v/100000
        row={"forced_coupled_v":v,"nominal_rail_v":rail,"ideal_current_a":current}
        if current<currents[0]or current>currents[-1]+1e-16:
            row.update(status="source_graph_domain_refusal")
        else:
            j=min(bisect.bisect_right(currents,current)-1,len(currents)-2)
            lo,hi=graph[j:j+2]
            slope=(hi["typical_forward_v"]-lo["typical_forward_v"])/(hi["current_a"]-lo["current_a"])
            intercept=lo["typical_forward_v"]-slope*lo["current_a"]
            w=reference(v,slope,intercept)
            if max(abs(w[1]),abs(w[4]))>=rail:
                row.update(status="necessary_rail_refusal",selected_segment=j)
            else:
                g=spice(deck(v,slope,intercept,rail,model),PROBES)
                inside=lo["current_a"]-SEGMENT_LIMIT<=g[-1]<=hi["current_a"]+SEGMENT_LIMIT
                verr=abs(g[4]-w[4]);ierr=abs(g[-1]-w[-1])
                row.update(status="candidate_segment_comparison",selected_segment=j,expected_v_and_a=w,actual_v_and_a=g,
                           within_graph_segment=inside,output_error_v=verr,current_error_a=ierr,
                           candidate_pass=inside and verr<=V_LIMIT and ierr<=I_LIMIT)
        rows.append(row)
    tested=[q for q in rows if q["status"]=="candidate_segment_comparison"]
    return {"scope":"BMC082_bounded_typical_forward_segment_and_translated_TL074_candidate_core",
            "candidate_model_sha256":TL074_SHA,"diode_graph_document_sha256":DIODE_SHA,"rows":rows,
            "tested":len(tested),"candidate_passes":sum(q["candidate_pass"]for q in tested),
            "graph_domain_refusals":sum(q["status"]=="source_graph_domain_refusal"for q in rows),
            "rail_refusals":sum(q["status"]=="necessary_rail_refusal"for q in rows),
            "segment_refusals":sum(not q["within_graph_segment"]for q in tested),
            "voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,"segment_tolerance_a":SEGMENT_LIMIT,
            "native_POLY_and_physical_diode_switching_qualified":False,"12V_extrapolation_diagnostic":True,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
