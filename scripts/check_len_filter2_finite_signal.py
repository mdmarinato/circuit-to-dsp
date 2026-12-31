"""Actual translated finite TL074 single-channel fixed Filter2 signal comparison."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_ideal_signal import deck,expected,CASES,PROBES
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FREQS=(75,375,825,2250,6250,11250,17250,19750)
LIMITS=(.001,.05)
AMPS={"EBUF buffer 0 plus buffer 1e9":"XBUF plus buffer vp vn buffer TL074",
      "EA a 0 0 amin 1e9":"XA 0 amin vp vn a TL074",
      "EH hp 0 q hmin 1e9":"XH q hmin vp vn hp TL074",
      "EB bp 0 0 bmin 1e9":"XB 0 bmin vp vn bp TL074",
      "EL lp 0 0 lmin 1e9":"XL 0 lmin vp vn lp TL074",
      "EO raw 0 op omin 1e9":"XO op omin vp vn raw TL074"}
def finite_deck(model,mode,f,q,g,source,load,rail):
    if rail not in (12,15):raise ValueError("Unknown explicit rail.")
    text=deck(mode,f,q,g,source,load)
    for a,b in AMPS.items():
        if text.count(a)!=1:raise ValueError("Original ideal source seam differs.")
        text=text.replace(a,b)
    text=text.replace(".netlist\n",f".netlist\nVP vp 0 {rail}\nVN vn 0 {-rail}\n",1)
    return text[:-5]+model.strip()+"\n.end\n"
def verdict(v,t):
    if abs(t)<1e-15 or abs(v)<1e-15:return {"pass":False,"reason":"Near-zero active reference."}
    ratio=v/t;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
    return {"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    source= switch_review(directory)
    if source["derived_fixed_mode_if_bridge_present"]!={"up":["HP"],"center":["BP"],"down":["LP"]}:raise ValueError("Fixed selection differs.")
    original=model_bytes(model_path,TL074_SHA)
    try:
        ac_responses({"original":finite_deck(original,"bp",.2,.2,.25,1000,10000,12)},(1000,),probes=PROBES)
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product(CASES,(12,15)))
    refs=ac_responses({str(i):finite_deck(model,*config[1:],rail) for i,(config,rail) in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,((channel,mode,f,q,g,s,l),rail) in enumerate(cases):
        v=np.asarray(refs[str(i)]);target=np.asarray([expected(mode,f,q,g,s,l,hz) for hz in FREQS])
        ports=[]
        for j,port in enumerate(PROBES):
            checks=[verdict(v[k,j],target[k,j]) for k in range(len(FREQS))]
            ports.append({"port":port,"observed":len(FREQS),"passed":sum(z["pass"] for z in checks),
                 "max_db":max(z.get("db",0) for z in checks),"max_deg":max(z.get("deg",0) for z in checks),
                 "refused_hz":[hz for hz,z in zip(FREQS,checks) if not z["pass"]],
                 "actual_complex_v":[[float(z.real),float(z.imag)] for z in v[:,j]]})
        rows.append({"channel":channel,"mode":mode,"frequency_resistance_fraction":f,"Q_resistance_fraction":q,
                     "gain_resistance_fraction":g,"source_ohm":s,"load_ohm":l,"rail_v":rail,"ports":ports})
    return {"scope":"actual_translated_TL074_fixed_independent_single_channel_Filter2_only","model_sha256":TL074_SHA,
            "original_attempt":original_status,"frequency_hz":FREQS,"limits_db_deg":LIMITS,"rows":rows,
            "actual_pot_taper_qualified":False,"actual_switch_bridge_qualified":False,"original_vendor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
