"""Fixed 8x causal host, exhaustive simultaneous small-signal mask holdout.

All 64 masks are applied at the explicit external jack boundary; each host
uses the measured all-plugged small-signal fit. This is continuous fixed
mask playback, not modeled insertion transients, hardware, or LED behavior.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_adder_fit import joint_source
from scripts.check_len_adder_host import FIT,BASE,harness,native_render,js_compile,js_render,verdict
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_native_polyphase_host import native_executable
from scripts import check_oversampled_host_fidelity as direct

FACTOR=8
FREQS=(500,1000,2000,5000,10000,15000)
AMP=.05
N=2400
SETTLE=256
IDLE_LIMIT=1e-7


def stimulus():
    t=np.arange(N+SETTLE)/BASE
    return AMP*np.sin(2*np.pi*t[:,None]*np.array(FREQS)[None,:]+np.arange(6)[None,:]*.37)


def measure(m74,m72):
    fits=json.loads(FIT.read_text())["results"]
    refs=ac_responses({f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail)
                       for rail in (12,15) for driver in range(1,7)},FREQS,probes=PROBES)
    full=stimulus()
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(SETTLE,N+SETTLE)))
    sx=angle@full[SETTLE:]
    align=direct.alignment(FREQS,FACTOR)
    rows=[];hosts=[]
    for rail in (12,15):
        population=[r for r in fits if r["rail_v"]==rail and r["denominator_order"]==3]
        src=joint_source(population,BASE*FACTOR);code=js_compile(src)
        with native_executable(src,BASE*FACTOR,harness=harness(FACTOR)) as (exe,identity):
            peak=0.
            for mask in itertools.product((False,True),repeat=6):
                x=full*np.asarray(mask,dtype=float)[None,:]
                js=js_render(code,x,FACTOR); native=native_render(exe,x)
                peak=max(peak,float(np.max(abs(js-native))))
                j=angle@js[SETTLE:];n=angle@native[SETTLE:]
                for i,f in enumerate(FREQS):
                    target=np.asarray(refs[f"{rail}-{i+1}"])[i,i//3]
                    for output in (0,1):
                        row={"rail_v":rail,"mask":"".join(str(int(v)) for v in mask),"driver":i+1,"output":output+1,"hz":f,
                             "expected_active":bool(mask[i] and i//3==output)}
                        if row["expected_active"]:
                            row["JS"]=verdict(j[i,output]*align[i]/sx[i,i],target)
                            row["native"]=verdict(n[i,output]*align[i]/sx[i,i],target)
                        else:
                            jidle=float(abs(j[i,output])*2/N);nidle=float(abs(n[i,output])*2/N)
                            row.update(JS_idle_v=jidle,native_idle_v=nidle,JS={"pass":jidle<=IDLE_LIMIT},native={"pass":nidle<=IDLE_LIMIT})
                        rows.append(row)
            hosts.append({"rail_v":rail,"factor":FACTOR,"max_JS_native_abs":peak,"identities":identity})
    return {"scope":"fixed_jack_boundary_exhaustive_small_signal_multitone_host_only","factor":FACTOR,
            "rate":BASE,"frequency_hz":FREQS,"stimulus_amplitude_v":AMP,"settle_samples":SETTLE,
            "measured_samples":N,"idle_limit_v":IDLE_LIMIT,"mask_count":64,"observations":rows,
            "hosts":hosts,"whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
