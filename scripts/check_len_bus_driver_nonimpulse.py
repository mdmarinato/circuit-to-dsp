"""Actual simultaneous disjoint multitone signal through fixed causal host.

Synthetic AC-deviation inputs only, not a music or gate-threshold test. Compare
each frequency to independent actual translated-vendor AC, verify inactive
and cross-input paths, separate-versus-joint response, reset, partition and tail.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_host import (BASE,FACTOR,STATES,SOURCE_OHMS,OUT_PROBES,joint_source,qualified_fits,source_review,audit,
    model_bytes,TL074_SHA,translate_linear_poly,ac_responses,vendor_deck,LIMITS,IDLE_LIMIT,status,harness,js_render,
    js_compile,native_executable,native_render,alias_check,direct)

TONES=((1370,4310,9850),(750,6370,17630))
AMPLITUDES=(.10,.07,.045)
PHASES=(0.,.37,-.61)
SETTLE=256
WINDOW=4800
TAIL=512


def stimulus():
    n=SETTLE+WINDOW;t=np.arange(n)/BASE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for f,a,p in zip(fs,AMPLITUDES,PHASES)) for fs in TONES])
    return np.vstack((x,np.zeros((TAIL,2))))


def coeff(x,f):
    t=np.arange(SETTLE,SETTLE+WINDOW)
    wave=np.exp(-2j*np.pi*f*t/BASE)
    return wave@x[SETTLE:SETTLE+WINDOW]/WINDOW


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),STATES,(False,True),SOURCE_OHMS));freq=tuple(sorted(TONES[0]+TONES[1]))
    refs=ac_responses({f"{i}-{drv}":vendor_deck(model,mask,closed,drv,rs,rail)
                      for i,(rail,mask,closed,rs) in enumerate(cases) for drv in (0,1)},freq,probes=OUT_PROBES)
    x=stimulus();a=x.copy();a[:,1]=0;b=x.copy();b[:,0]=0
    hosts=[];rows=[]
    for i,(rail,mask,closed,rs) in enumerate(cases):
        s=joint_source(fits,rail,mask,closed,rs,BASE*FACTOR);code=js_compile(s)
        with native_executable(s,BASE*FACTOR,harness=harness()) as (exe,identity):
            js=js_render(code,x);native=native_render(exe,x)
            jp=js_render(code,x,direct.partition(len(x)));jw=js_render(code,x,wire=True);nw=native_render(exe,x,wire=True)
            ja=js_render(code,a);jb=js_render(code,b)
            na=native_render(exe,a);nb=native_render(exe,b)
            if not np.array_equal(native,native_render(exe,x)):raise ValueError("Native reset mismatch.")
            if not all(alias_check(v,closed) for v in (js,jp,native)):raise ValueError("Bus alias mismatch.")
            common={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs}
            hosts.append({**common,"JS_native_peak_v":float(np.max(abs(js-native))),
                          "JS_partition_peak_v":float(np.max(abs(js-jp))),
                          "JS_superposition_peak_v":float(np.max(abs(js-ja-jb))),
                          "native_superposition_peak_v":float(np.max(abs(native-na-nb))),
                          "JS_final64_peak_v":float(np.max(abs(js[-64:]))),"native_final64_peak_v":float(np.max(abs(native[-64:]))),
                          "native_reset_exact":True,"bus_terminal_relation_exact":True,"identities":identity})
            for drv,fs in enumerate(TONES):
                ref=np.asarray(refs[f"{i}-{drv}"])
                for f in fs:
                    drive=coeff(x[:,drv],f)
                    if abs(drive)<.01:raise ValueError("Missing independent stimulus tone.")
                    for j,port in enumerate(OUT_PROBES):
                        active=bool(mask[drv] and ((j<4 and j//2==drv) or (j>=4 and closed and j-4==drv)))
                        target=ref[freq.index(f),j]
                        row={**common,"driver":drv,"port":port,"hz":f,"active":active}
                        for name,trace,wire in (("JS",js,jw),("native",native,nw)):
                            z=coeff(trace[:,j],f)
                            row[name+"_absolute"]=status(z/drive*np.exp(2j*np.pi*f*direct.DELAY/BASE),target,active)
                            if active:
                                w=coeff(wire[:,j],f)
                                row[name+"_wire_relative"]=status(z/w,target,active)
                            else:row[name+"_wire_relative"]=status(z/drive,target,False)
                        rows.append(row)
    return {"scope":"actual_causal_bus_driver_independent_multitone_AC_only","base_rate":BASE,"factor":FACTOR,
            "tones_hz":TONES,"amplitudes_v":AMPLITUDES,"phase_rad":PHASES,"settle_samples":SETTLE,
            "window_samples":WINDOW,"tail_samples":TAIL,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "hosts":hosts,"observations":rows,"whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
