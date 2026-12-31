"""Exact isolated input divider and TL074 non-inverting stage; no BJT substitute."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_topology import measure as topology
from scripts.check_len_wavefolder_input import audit as divider_audit,expected,FRACTIONS
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FREQS=(20,125,1000,5000,10000,20000,40000)
SOURCES=(0,1000)
LOADS=(10000,100000)
LIMITS=(.001,.05)
def audit(ledger):
    divider_audit(ledger);p={v["ref"]:v for v in ledger}
    for c,rg,rf,plus,minus,out in ((1,2,3,"5","6","7"),(2,17,18,"10","9","8")):
        m=p["U1"]["contacts"][minus];o=p["U1"]["contacts"][out]
        if p["U1"]["manufacturer_part"]!="TL074BCN" or p["U1"]["contacts"][plus]!=f"IN-ATTEN-{c}" or p[f"R{rg}"]["value"]!="100K" or set(p[f"R{rg}"]["contacts"].values())!={m,"GND"} or p[f"R{rf}"]["value"]!="18K" or set(p[f"R{rf}"]["contacts"].values())!={m,o}:
            raise ValueError("Exact non-inverting stage differs.")
def deck(model,frac,source,load,rail):
    if frac not in FRACTIONS or source not in SOURCES or load not in LOADS or rail not in (12,15):raise ValueError("Unknown explicit bench boundary.")
    rows=[".netlist",("Vinput jack 0 AC 1" if source==0 else "Vinput ext 0 AC 1")]
    if source:rows.append(f"RS ext jack {source}")
    rows += ["Rseries jack top 499k",f"Rtop top wiper {100000*(1-frac):.17g}",f"Rbottom wiper 0 {100000*frac:.17g}",
             "RG minus 0 100k","RF minus out 18k",f"RL out 0 {load}",f"VP vp 0 {rail}",f"VN vn 0 {-rail}"]
    if model is None:rows.append("EA out 0 wiper minus 1e9")
    else:rows.extend(("Xamp wiper minus vp vn out TL074",model.strip()))
    return "\n".join(rows+[".end",""])
def observe(z,target):
    if abs(z)<1e-15 or abs(target)<1e-15:raise ValueError("Near-zero comparison.")
    ratio=z/target;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
    return {"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    audit(topology(directory)["ledger"]);original=model_bytes(model_path,TL074_SHA)
    try:
        ac_responses({"original":deck(original,.5,1000,100000,12)},(1000,),probes=("wiper","out"))
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product((1,2),FRACTIONS,SOURCES,LOADS,(12,15)))
    ideal=ac_responses({str(i):deck(None,f,s,l,r) for i,(_,f,s,l,r) in enumerate(cases)},FREQS,probes=("wiper","out"))
    actual=ac_responses({str(i):deck(model,f,s,l,r) for i,(_,f,s,l,r) in enumerate(cases)},FREQS,probes=("wiper","out"))
    rows=[]
    for i,(channel,frac,source,load,rail) in enumerate(cases):
        a=np.asarray(actual[str(i)]);b=np.asarray(ideal[str(i)])
        independent_wiper=expected(frac,source,None)[1];target=(independent_wiper,independent_wiper*1.18)
        err=float(np.max(abs(b-np.asarray(target)[None,:])))
        if err>2e-7:raise ValueError("Independent ideal topology differs.")
        for k,hz in enumerate(FREQS):
            for j,port in enumerate(("wiper","BJT_base_drive_observation")):
                z=a[k,j]
                rows.append({"channel":channel,"fraction_from_ground":frac,"source_ohm":source,"explicit_output_load_ohm":load,
                    "rail_v":rail,"hz":hz,"port":port,"actual_complex_v":[float(z.real),float(z.imag)],
                    "independent_ideal_v":target[j],"ideal_control_max_error_v":err,**observe(z,target[j])})
    return {"scope":"isolated_original_input_and_noninverting_TL074_translated_signal_only","model_sha256":TL074_SHA,
            "original_attempt":original_status,"frequency_hz":FREQS,"limits_db_deg":LIMITS,"rows":rows,
            "BJT_base_load_represented":False,"actual_transistor_model_qualified":False,"original_vendor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
