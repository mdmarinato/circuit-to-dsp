"""Exact v1 interstage AC with explicit collector-source and base-load boundary."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_wavefolder_v1_input import FREQS,DB_LIMIT,PHASE_LIMIT
LOADS=(None,10000,100000,1000000)
PROBES=("amp","base")

def deck(model,load,wrong=False):
    rows=[".netlist","Vdrive collector 0 AC 1","Rin collector minus 10k","Rfeedback amp minus 120k",
          "Vplus vp 0 12","Vminus vn 0 -12","Xamp 0 minus vp vn amp TL074",
          f"Cinter amp postcap {'1360n' if wrong else '680n'}","RtoBase postcap base 27k","RbaseReturn base 0 68k"]
    if load is not None:rows.append(f"Rload base 0 {load}")
    return "\n".join([*rows,model.strip(),".end",""])

def reference(load,hz):
    r=68000 if load is None else 1/(1/68000+1/load)
    return (-12,-12*r/(27000+r+1/(2j*np.pi*hz*680e-9)))

def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    data=ac_responses({str(i):deck(model,l)for i,l in enumerate(LOADS)},FREQS,probes=PROBES);rows=[]
    for i,load in enumerate(LOADS):
        for hz,obs in zip(FREQS,data[str(i)]):
            for node,z,w in zip(PROBES,obs,reference(load,hz)):
                ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append(dict(explicit_base_load_ohm=load,frequency_hz=hz,node=node,actual_complex=[z.real,z.imag],
                      independent_complex=[w.real,w.imag],error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT}))
    wrong=ac_responses({"wrong":deck(model,100000,True)},(20,),probes=PROBES)["wrong"][0][1]
    neg=float(abs(wrong-reference(100000,20)[1]))
    if neg<.1:raise ValueError("Doubled original interstage capacitance escaped")
    return {"scope":"original_v1_actual_translated_TL074_conditional_interstage_AC","model_sha256":TL074_SHA,
            "gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"rows":rows,"observations":len(rows),
            "passes":sum(x["pass"]for x in rows),"doubled_capacitor_error_V":neg,
            "actual_BJT_collector_voltage_and_base_loading_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
