"""Actual translated finite joint Filter2 input-normal signal reference."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_joint_ideal import joint_deck,predicted,CASES,PAIRS,OUTPUTS
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FREQS=(110,490,1370,2870,6700,11900,19700)
LIMITS=(.001,.05)
IDLE=1e-8
def finite_deck(model,mask,d,pair,source,load,rail):
    if rail not in (12,15):raise ValueError("Unknown explicit rail.")
    text=joint_deck(mask,d,pair,source,load)
    for i in (1,2):
        for name,output,plus,minus in (("EBUF","buffer","plus","buffer"),("EA","a","0","amin"),("EH","hp","q","hmin"),
                                      ("EB","bp","0","bmin"),("EL","lp","0","lmin"),("EO","raw","op","omin")):
            positive="0" if plus=="0" else plus+str(i)
            old=f"{name}{i} {output}{i} 0 {positive} {minus}{i} 1e9"
            new=f"X{name}{i} {positive} {minus}{i} vp vn {output}{i} TL074"
            if text.count(old)!=1:raise ValueError("Exact ideal source transformation seam differs.")
            text=text.replace(old,new)
    text=text.replace(".netlist\n",f".netlist\nVP vp 0 {rail}\nVN vn 0 {-rail}\n",1)
    return text[:-5]+model.strip()+"\n.end\n"
def verdict(v,t):
    if abs(t)<1e-15:
        idle=float(abs(v));return {"active":False,"idle_v":idle,"pass":idle<=IDLE}
    if abs(v)<1e-15:return {"active":True,"pass":False,"reason":"Near-zero actual active reference."}
    ratio=v/t;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
    return {"active":True,"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    source=switch_review(directory)
    if source["actual_bridge_copper_continuity_qualified"] is not False:raise ValueError("Original board scope differs.")
    original=model_bytes(model_path,TL074_SHA)
    try:
        ac_responses({"original":finite_deck(original,(True,False),0,PAIRS[0],1000,10000,12)},(1000,),probes=OUTPUTS)
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product(CASES,(12,15)))
    actual=ac_responses({str(i):finite_deck(model,mask,d,PAIRS[p],s,l,rail) for i,((mask,d,p,(s,l)),rail) in enumerate(cases)},FREQS,probes=OUTPUTS)
    rows=[]
    for i,((mask,d,p,(s,l)),rail) in enumerate(cases):
        v=np.asarray(actual[str(i)]);target=np.asarray([predicted(mask,d,PAIRS[p],s,l,hz) for hz in FREQS])
        probes=[]
        for j,port in enumerate(OUTPUTS):
            checks=[verdict(v[k,j],target[k,j]) for k in range(len(FREQS))]
            a=[z for z in checks if z["active"]];idle=[z for z in checks if not z["active"]]
            probes.append({"port":port,"active_observed":len(a),"active_passed":sum(z["pass"] for z in a),
                "idle_observed":len(idle),"idle_passed":sum(z["pass"] for z in idle),
                "max_db":max((z.get("db",0) for z in a),default=None),"max_deg":max((z.get("deg",0) for z in a),default=None),
                "max_idle_v":max((z["idle_v"] for z in idle),default=None),
                "refused_hz":[hz for hz,z in zip(FREQS,checks) if not z["pass"]],
                "actual_complex_v":[[float(z.real),float(z.imag)] for z in v[:,j]]})
        rows.append({"input_mask":mask,"driven_input":d+1,"pair_index":p,"source_ohm":s,"load_ohm":l,"rail_v":rail,"probes":probes})
    return {"scope":"actual_translated_TL074_joint_Filter2_fixed_input_normal_signal_only","model_sha256":TL074_SHA,"original_attempt":original_status,
        "frequencies_hz":FREQS,"probe_nodes":OUTPUTS,"pairs":PAIRS,"limits_db_deg":LIMITS,"idle_limit_v":IDLE,"rows":rows,
        "actual_switch_bridge_qualified":False,"actual_pot_taper_qualified":False,"original_vendor_model_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
