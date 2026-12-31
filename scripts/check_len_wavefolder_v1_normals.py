"""Conditional source-normal and external-plug routing, not physical switch evidence."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_wavefolder_v1_input import FREQS,DB_LIMIT,PHASE_LIMIT,ZERO_LIMIT
PROBES=("tip","wiper","amp")
MODES=("normal","plug")
STIMULI=("out1","external")
RESISTANCES=(1000,10000)

def deck(model,ch,mode,stimulus,source_r,wrong=False):
    rows=[".netlist",f"Vprevious prev 0 AC {int(stimulus=='out1')}",f"Vexternal ext 0 AC {int(stimulus=='external')}",
          f"Rprev prev out1 {source_r}","Rout1 out1 0 100k",f"Rext ext plug {source_r}",
          f"Vselected tip {'plug' if mode=='plug' else ('out1' if ch==2 and not wrong else '0')} 0",
          "Rin tip high 499k","Rtop high wiper 50k","Rbottom wiper 0 50k",
          "Rground minus 0 100k","Rfeedback amp minus 18k","Vplus vp 0 12","Vminus vn 0 -12",
          "Xamp wiper minus vp vn amp TL074","Rload amp 0 100k"]
    return "\n".join([*rows,model.strip(),".end",""])

def reference(ch,mode,stimulus,source_r):
    if mode=="plug":
        tip=599000/(599000+source_r) if stimulus=="external" else 0.
    elif ch==2 and stimulus=="out1":
        r=1/(1/100000+1/599000);tip=r/(r+source_r)
    else:tip=0.
    w=tip*50000/599000
    return (tip,w,1.18*w)

def measure(directory,model_path):
    t=topology(directory)
    if not (t["conditional_same_number_header_mating"] and t["conditional_J5_input_normal_ground"] and t["conditional_J7_input_normal_OUT1"]):
        raise ValueError("Original documented normal differs")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));cases=list(itertools.product((1,2),MODES,STIMULI,RESISTANCES));rows=[]
    data=ac_responses({str(i):deck(model,*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    for i,c in enumerate(cases):
        for hz,obs in zip(FREQS,data[str(i)]):
            for node,z,w in zip(PROBES,obs,reference(*c)):
                row=dict(channel=c[0],conditional_jack=c[1],excitation=c[2],source_impedance_ohm=c[3],frequency_hz=hz,node=node,
                         actual_complex=[z.real,z.imag],independent_real=w)
                if w==0:
                    e=float(abs(z));row.update(zero_target=True,absolute_error_V=e,**{"pass":e<=ZERO_LIMIT})
                else:
                    ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
                rows.append(row)
    c=(2,"normal","out1",1000)
    wrong=ac_responses({"wrong":deck(model,*c,wrong=True)},(1000,),probes=PROBES)["wrong"][0][2]
    neg=float(abs(wrong-reference(*c)[2]))
    if neg<.05:raise ValueError("Wrong normal escaped")
    return {"scope":"conditional_original_v1_normals_and_forced_source_TL074_input","model_sha256":TL074_SHA,
            "gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"zero_limit_V":ZERO_LIMIT,"rows":rows,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"wrong_normal_error_V":neg,
            "physical_switch_and_header_mating_qualified":False,"actual_previous_fold_output_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
