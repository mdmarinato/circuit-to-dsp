"""Actual independent simultaneous two-input causal translated-model comparison."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,qualify,profile_key,BASE,FACTOR
from scripts.check_len_attenuverter_host import source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,vendor_deck,ac_responses,LIMITS,IDLE_LIMIT
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_adder_host import native_render

# Coherent 0.1-second window, independent non-overlapping frequencies per driver.
TONES=((340,19730),(1230,15770))
AMPS=(.03,.02)
PHASES=(.13,-.37)
SETTLE=4096
WINDOW=4800

def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    return np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])

def verdict(v,target,active):
    if not active:
        idle=float(max(abs(v),abs(target)));return {"idle_v_per_unit":idle,"pass":idle<=IDLE_LIMIT}
    if min(abs(v),abs(target))<1e-15:return {"pass":False,"reason":"Near-zero active ratio."}
    z=v/target;db=float(abs(20*np.log10(abs(z))));deg=float(abs(np.angle(z,deg=True)))
    return {"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}

def measure(directory,model_path):
    bank=source_bank();audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    freq=sorted(f for fs in TONES for f in fs)
    profiles=bank["profiles"];refs=ac_responses({f"{i}-{d}":vendor_deck(model,tuple(v["mask"]),tuple(v["gain_fraction"]),d,v["rail_v"])
         for i,v in enumerate(profiles) for d in (1,2)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:];rows=[];hosts=[]
    for i,v in enumerate(profiles):
        rail,mask,frac=profile_key(v)
        with native_executable(v["source"],BASE*FACTOR,harness=bank["harness"]) as (exe,identity):
            if identity!=v["original_identity"]:raise ValueError("Original compiler required for this diagnostic.")
            witness=qualify(exe,identity,v);y=native_render(exe,x)
            if not np.array_equal(y,native_render(exe,x)):raise ValueError("Simultaneous reset differs.")
        coeff=w@y[SETTLE:];hosts.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"identity":identity,
                      "basis_witness":witness,"peak_output_v":float(np.max(abs(y)))})
        for d,fs in enumerate(TONES):
            ref=np.asarray(refs[f"{i}-{d+1}"])
            for hz in fs:
                k=freq.index(hz);a=drive[k,d]
                if abs(a)<.009 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                for j in range(2):
                    # Fixed topology determines activity, not measured magnitude or pass outcome.
                    u1=mask[0] and d==0;u2=(d==1) if mask[1] else u1
                    active=bool(u1 if j==0 else u2 or (u1 and not mask[2]))
                    actual=coeff[k,j]/a*np.exp(2j*np.pi*hz*64/BASE)
                    rows.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"driver":d+1,"output":j+1,
                                 "hz":hz,"active":active,**verdict(actual,ref[k,j],active)})
    return {"scope":"actual_simultaneous_fixed_attenuverter_translated_signal_only","base_rate":BASE,"factor":FACTOR,
            "latency_samples":64,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,"settle_samples":SETTLE,
            "window_samples":WINDOW,"limits_db_deg":LIMITS,"idle_limit_v_per_unit":IDLE_LIMIT,"hosts":hosts,
            "observations":rows,"whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
