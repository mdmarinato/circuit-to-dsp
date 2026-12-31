"""Actual translated TL074 conditional original dual mix output only."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts.check_len_fx_mix_ideal import passive_lines,reference,FRACTIONS,LOADS,DRIVES,FREQS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
DB_LIMIT=.1
PHASE_LIMIT=2.
ZERO_LIMIT=1e-6

def deck(model,f,load,drive):
    rows=passive_lines(f,load,drive)+["Vplus vp 0 12","Vminus vn 0 -12"]
    rows.extend(f"Xamp{lane} 0 minus{lane} vp vn amp{lane} TL074"for lane in("one","two"))
    return "\n".join([".netlist",*rows,model.strip(),".end",""])

def measure(directory,model_path):
    t=topology(directory)
    if t["mix_pot_taper"]!="LIN":raise ValueError("Source pot taper differs")
    orig=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(orig)
    try:
        ac_responses({"raw":deck(orig,.5,100000,DRIVES[0])},(1000,),probes=PROBES);raw="observed_not_independently_qualified"
    except ValueError:raw="original_execution_refused"
    cases=list(itertools.product(FRACTIONS,LOADS,DRIVES))
    data=ac_responses({str(i):deck(model,*x)for i,x in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(f,l,d)in enumerate(cases):
        for hz,obs in zip(FREQS,data[str(i)]):
            for n,z,w in zip(PROBES,obs,reference(f,l,d,hz)):
                row={"conditional_electrical_wiper_fraction":f,"forced_output_load_ohm":l,"forced_dry_wet_port_voltages":d,
                     "frequency_hz":hz,"node":n,"actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)]}
                if abs(w)<1e-9:
                    e=float(abs(z));row.update(zero_target=True,absolute_error_V=e,**{"pass":e<=ZERO_LIMIT})
                else:
                    ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
                rows.append(row)
    return {"scope":"actual_translated_TL074_original_dual_mix_output_conditional_fixed_resistance","model_sha256":TL074_SHA,
            "original_attempt":raw,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"zero_limit_V":ZERO_LIMIT,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,
            "matched_pot_gangs_assumed_fixed_resistance":True,"physical_pot_tracking_verified":False,
            "actual_ABE_and_dry_source_impedance_qualified":False,"exact_packaged_TL074BCN_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
