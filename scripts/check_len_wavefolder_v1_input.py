"""Conditional exact historical v1 input attenuator and TL074 preamp transfer."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FRACTIONS=(0.,.25,.5,.75,1.)
LOADS=(10000,100000,1000000)
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
PROBES=("wiper","amp")
DB_LIMIT=.1
PHASE_LIMIT=2.
ZERO_LIMIT=1e-6

def deck(model,f,l):
    bottom=f*100000;top=(1-f)*100000
    return "\n".join([".netlist","Vdrive drive 0 AC 1","Rin drive high 499k",
        f"Rtop high wiper {top}"if top else "Vshorttop high wiper 0",
        f"Rbottom wiper 0 {bottom}"if bottom else "Vshortbottom wiper 0 0",
        "Rground minus 0 100k","Rfeedback amp minus 18k","Vplus vp 0 12","Vminus vn 0 -12",
        "Xamp wiper minus vp vn amp TL074",f"Rload amp 0 {l}",model.strip(),".end",""])

def reference(f,l,hz):
    w=f*100000/(499000+100000)
    return (w,1.18*w)

def measure(directory,model_path):
    t=topology(directory)
    if not t["conditional_same_number_header_mating"]or t["input_pot_BOM_taper"]!="LIN":raise ValueError("Original input source not bound")
    orig=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(orig)
    cases=list(itertools.product(FRACTIONS,LOADS));data=ac_responses({str(i):deck(model,*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(f,l)in enumerate(cases):
        for hz,obs in zip(FREQS,data[str(i)]):
            for n,z,w in zip(PROBES,obs,reference(f,l,hz)):
                row={"conditional_pot_electrical_fraction":f,"forced_base_stage_load_ohm":l,"frequency_hz":hz,"node":n,
                     "actual_complex":[z.real,z.imag],"ideal_real":w}
                if w==0:
                    e=float(abs(z));row.update(zero_target=True,absolute_error_V=e,**{"pass":e<=ZERO_LIMIT})
                else:
                    ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
                rows.append(row)
    return {"scope":"actual_translated_TL074_original_v1_input_attenuator_with_conditional_panel_header_and_forced_base_stage_load",
            "model_sha256":TL074_SHA,"original_pot_BOM_taper":"LIN","ideal_input_max_wiper_gain":100000/599000,
            "nominal_ideal_amp_gain":1.18,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"zero_limit_V":ZERO_LIMIT,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,
            "same_for_original_two_source_channels":True,"actual_BJT_base_loading_qualified":False,"actual_header_mating_and_pot_angle_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
