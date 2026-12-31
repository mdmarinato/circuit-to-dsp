"""Simultaneous coherent technical multitone through the actual 4x host.

Compare settled complex phasors to the independently evaluated translated
small-signal macro, not to a synthesized song or physical transient.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_buff_mult_fit import external_source
from scripts.check_len_buff_mult_host import FIT,LIMITS,BASE,harness,native_render,js_render
from scripts.check_native_polyphase_host import native_executable
from scripts.check_oversampled_host_fidelity import partition,alignment
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES,STATES
from scripts.check_len_buff_mult_discrete import errors
from scripts.spice_decks import ac_responses

TONES=(310,1730,5790,8730,13450,19550)
N=4800
SETTLE=1024
TAIL=1024
FACTOR=4
IDLE_LIMIT=1e-7
WAVE_LIMIT=1e-7


def stimulus():
    n=np.arange(N+SETTLE)
    x=np.zeros((len(n)+TAIL,2))
    for i,f in enumerate(TONES):
        x[:len(n),i//3]+=(.03+.003*i)*np.sin(2*np.pi*f*n/BASE+.17*(i+1))
    if np.max(abs(x))>.15:raise ValueError("Predeclared small-signal stimulus exceeded bound.")
    return x


def measure(model):
    fits=json.loads(FIT.read_text())["fits"]
    variants={f"{rail}-{int(a)}{int(b)}-{side}":deck(model,(a,b),side,rail)
              for rail in (12,15) for a,b in STATES for side in (0,1)}
    refs=ac_responses(variants,TONES,probes=PROBES)
    x=stimulus(); n=np.arange(SETTLE,SETTLE+N)
    ang=2/N*np.exp(-2j*np.pi*np.outer(np.asarray(TONES)/BASE,n))
    input_phasors=ang@x[n]
    correction=alignment(TONES,FACTOR)
    rows=[];hosts=[]
    for rail,mask in itertools.product((12,15),STATES):
        source=external_source([r for r in fits if r["rail_v"]==rail],BASE*FACTOR,mask)
        js=js_render(source,x,FACTOR)
        js_blocks=js_render(source,x,FACTOR,partition(len(x)))
        with native_executable(source,BASE*FACTOR,harness=harness(FACTOR)) as (exe,identity):
            native=native_render(exe,x)
            reset=native_render(exe,x)
        raw=float(np.max(abs(js-native)));block=float(np.max(abs(js-js_blocks)))
        tail=float(max(np.max(abs(js[-128:])),np.max(abs(native[-128:]))))
        if raw>WAVE_LIMIT or block>1e-12 or not np.array_equal(native,reset) or tail>1e-10:
            raise ValueError("Failed raw waveform, state, reset, or silence-tail control.")
        jp=(ang@js[n])*correction[:,None];cp=(ang@native[n])*correction[:,None]
        for j,f in enumerate(TONES):
            side=j//3
            ref=np.asarray(refs[f"{rail}-{int(mask[0])}{int(mask[1])}-{side}"])
            for i in range(6):
                target=input_phasors[j,side]*ref[j,i+2]
                active=(mask[0] and side==0 if i<3 else
                        (mask[1] and side==1) or (not mask[1] and mask[0] and side==0))
                if active:
                    je=errors(jp[j,i],target);ne=errors(cp[j,i],target)
                    verdict=lambda e:all(v<=l for v,l in zip(e,LIMITS))
                else:
                    je=(float(abs(jp[j,i]-target)),);ne=(float(abs(cp[j,i]-target)),)
                    verdict=lambda e:e[0]<=IDLE_LIMIT
                rows.append({"rail":rail,"mask":list(mask),"output":i+1,"tone_hz":f,
                             "active":bool(active),"JS_error":list(je),"native_error":list(ne),
                             "JS_pass":verdict(je),"native_pass":verdict(ne)})
        hosts.append({"rail":rail,"mask":list(mask),"JS_native_raw_peak_v":raw,"JS_partition_peak_v":block,
                      "native_reset_exact":True,"tail_peak_v":tail,"identities":identity})
    return {"scope":"coherent_technical_multitone_translated_macro_small_signal_only",
            "tones_hz":TONES,"settled_frames":N,"startup_frames":SETTLE,"tail_frames":TAIL,
            "factor":FACTOR,"extra_latency_samples":64,"active_limits_db_deg":LIMITS,
            "idle_limit_v":IDLE_LIMIT,"waveform_limit_v":WAVE_LIMIT,"observations":rows,"hosts":hosts,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--model",required=True,type=Path)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure(translate_linear_poly(model)),indent=2,allow_nan=False))
