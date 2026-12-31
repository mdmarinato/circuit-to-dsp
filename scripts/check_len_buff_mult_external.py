"""Measured six-output fixed-jack-state external-source signal approximation."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_buff_mult_fit import external_source
from scripts.check_len_buff_mult_host import FIT,FREQS,LIMITS,N,BASE,harness,native_render,js_render
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES,STATES
from scripts.check_len_buff_mult_discrete import errors
from scripts.spice_decks import ac_responses
from scripts.check_oversampled_host_fidelity import alignment

FACTOR=4
IDLE_LIMIT=1e-7


def measure(model):
    fits=json.loads(FIT.read_text())["fits"]
    variants={f"{rail}-{int(a)}{int(b)}-{side}":deck(model,(a,b),side,rail)
              for rail in (12,15) for a,b in STATES for side in (0,1)}
    refs=ac_responses(variants,FREQS,probes=PROBES)
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    correction=alignment(FREQS,FACTOR)
    rows=[]; hosts=[]
    for rail,mask in itertools.product((12,15),STATES):
        source=external_source([r for r in fits if r["rail_v"]==rail],BASE*FACTOR,mask)
        with native_executable(source,BASE*FACTOR,harness=harness(FACTOR)) as (exe,identity):
            peak=0.
            for side in (0,1):
                x=np.zeros((N,2));x[0,side]=1.
                js=js_render(source,x,FACTOR);native=native_render(exe,x)
                peak=max(peak,float(np.max(abs(js-native))))
                ref=np.asarray(refs[f"{rail}-{int(mask[0])}{int(mask[1])}-{side}"])
                for i in range(6):
                    for j,f in enumerate(FREQS):
                        target=ref[j,i+2]
                        jv=(angle[j]@js[:,i])*correction[j]
                        nv=(angle[j]@native[:,i])*correction[j]
                        active=(mask[0] and side==0 if i<3 else
                                (mask[1] and side==1) or (not mask[1] and mask[0] and side==0))
                        if active:
                            je=errors(jv,target);ne=errors(nv,target)
                            verdict=lambda e:all(v<=l for v,l in zip(e,LIMITS))
                        else:
                            je=(float(abs(jv-target)),);ne=(float(abs(nv-target)),)
                            verdict=lambda e:e[0]<=IDLE_LIMIT
                        rows.append({"rail":rail,"mask":list(mask),"side":side,"output":i+1,"hz":f,
                                     "active":bool(active),"JS_error":list(je),"native_error":list(ne),
                                     "JS_pass":verdict(je),"native_pass":verdict(ne)})
            hosts.append({"rail":rail,"mask":list(mask),"JS_native_impulse_peak":peak,"identity":identity})
    return {"scope":"fixed_jack_external_source_approximation_translated_macro_only",
            "factor":FACTOR,"latency_samples":64,"frequency_hz":FREQS,"active_limits_db_deg":LIMITS,
            "idle_limit":IDLE_LIMIT,"observations":rows,"hosts":hosts,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--model",required=True,type=Path)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure(translate_linear_poly(model)),indent=2,allow_nan=False))
