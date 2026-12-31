"""Out-of-domain sensitivity of the unchanged fixed-load external approximation.

The fitted host is not retuned to the holdout loads or source impedances.
Nonpassing cases remain explicit refusals, not an automatic migration.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_buff_mult_fit import external_source
from scripts.check_len_buff_mult_host import FIT,FREQS,LIMITS,N,BASE,harness,native_render,js_render
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES,LOADS
from scripts.check_len_buff_mult_discrete import errors
from scripts.spice_decks import ac_responses
from scripts.check_oversampled_host_fidelity import alignment

# Boundary perturbations are independent diagnostic assumptions, not drawing components.
SCENARIOS={"nominal":(1000,LOADS),"light_load":(1000,(1_000_000,)*6),
           "heavy_load":(1000,(1000,)*6),"low_source_impedance":(100,LOADS),
           "high_source_impedance":(10000,LOADS)}
FACTOR=4


def changed_deck(model,side,rail,scenario):
    resistance,loads=SCENARIOS[scenario]
    src=deck(model,(True,True),side,rail)
    for old,new in (("RSA sa in1 1000",f"RSA sa in1 {resistance}"),
                    ("RSB sb in2 1000",f"RSB sb in2 {resistance}")):
        if src.count(old)!=1:raise ValueError("Unrecognized source boundary.")
        src=src.replace(old,new)
    for i,(a,b) in enumerate(zip(LOADS,loads),1):
        old=f"Rload{i} o{i} 0 {a}\n";new=f"Rload{i} o{i} 0 {b}\n"
        if src.count(old)!=1:raise ValueError("Unrecognized load boundary.")
        src=src.replace(old,new)
    return src


def measure(model):
    fits=json.loads(FIT.read_text())["fits"]
    variants={f"{rail}-{side}-{scenario}":changed_deck(model,side,rail,scenario)
              for rail in (12,15) for side in (0,1) for scenario in SCENARIOS}
    refs=ac_responses(variants,FREQS,probes=PROBES)
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    corr=alignment(FREQS,FACTOR)
    rows=[]
    for rail in (12,15):
        source=external_source([r for r in fits if r["rail_v"]==rail],BASE*FACTOR,(True,True))
        with native_executable(source,BASE*FACTOR,harness=harness(FACTOR)) as (exe,_):
            for side in (0,1):
                x=np.zeros((N,2));x[0,side]=1
                js=js_render(source,x,FACTOR);native=native_render(exe,x)
                # Outputs are reused, not silently refitted for each scenario.
                jy=(angle@js)*corr[:,None];ny=(angle@native)*corr[:,None]
                for scenario in SCENARIOS:
                    ref=np.asarray(refs[f"{rail}-{side}-{scenario}"])
                    for i in range(3*side,3*side+3):
                        for j,f in enumerate(FREQS):
                            target=ref[j,i+2];je=errors(jy[j,i],target);ne=errors(ny[j,i],target)
                            verdict=lambda e:all(v<=l for v,l in zip(e,LIMITS))
                            rows.append({"rail":rail,"output":i+1,"hz":f,"scenario":scenario,
                                         "JS_error_db_deg":list(je),"native_error_db_deg":list(ne),
                                         "JS_pass":verdict(je),"native_pass":verdict(ne)})
    return {"scope":"unchanged_fixed_host_loading_holdout_translated_macro_only",
            "scenarios":{key:{"source_ohm":r,"loads_ohm":v} for key,(r,v) in SCENARIOS.items()},
            "limits_db_deg":LIMITS,"frequency_hz":FREQS,"factor":FACTOR,"observations":rows,
            "retuned":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--model",required=True,type=Path)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure(translate_linear_poly(model)),indent=2,allow_nan=False))
