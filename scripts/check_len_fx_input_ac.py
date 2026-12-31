"""Original attenuator and dry buffer with forced external coupling loads."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
LOADS=(10000,100000,1000000)
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
PROBES=("atten","abein","dry")
DB_LIMIT=.1
PHASE_LIMIT=2.

def deck(model,a,d):
    return "\n".join([".netlist","Vdrive drive 0 AC 1","R6 drive minus 100k","R5 atten minus 20k","C8 atten minus 5.6p",
        "Vplus vp 0 12","Vminus vn 0 -12","Xatten 0 minus vp vn atten TL072","Xdry atten drybuf vp vn drybuf TL072",
        "C9 atten abein 10u","C10 drybuf dry 10u",f"Rabe abein 0 {a}",f"Rdry dry 0 {d}",
        model.strip(),".end",""])

def reference(a,d,f):
    s=2j*np.pi*f;h=-.2/(1+s*20000*5.6e-12)
    c=lambda r:s*r*10e-6/(1+s*r*10e-6)
    return (h,h*c(a),h*c(d))

def measure(directory,model_path):
    t=topology(directory);orig=model_bytes(model_path,TL072_SHA);m=translate_linear_poly(orig)
    try:
        ac_responses({"raw":deck(orig,100000,100000)},(1000,),probes=PROBES);raw="observed_not_independently_qualified"
    except ValueError:raw="original_execution_refused"
    cases=list(itertools.product(LOADS,repeat=2))
    actual=ac_responses({str(i):deck(m,*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(a,d)in enumerate(cases):
        for f,obs in zip(FREQS,actual[str(i)]):
            for n,z,w in zip(PROBES,obs,reference(a,d,f)):
                ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append({"forced_ABE_load_ohm":a,"forced_dry_load_ohm":d,"frequency_hz":f,"node":n,
                    "actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)],"error_db":db,"error_deg":deg,"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
    return {"scope":"actual_translated_TL072_original_input_and_dry_coupling_forced_loads","model_sha256":TL072_SHA,
            "original_attempt":raw,"fixed_gain_nominal":-.2,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,
            "actual_ABE_input_impedance_bias_qualified":False,"actual_mix_pot_load_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
