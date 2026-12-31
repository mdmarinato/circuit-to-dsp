"""Independent actual translated comparison of browser-compatible JS runtime."""
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_scoped_adder_source import profile_id
from scripts.check_len_adder_boundary_discrete import BOUNDARIES
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses
from scripts.export_scoped_adder import BASE

TONES=((310,14510),(740,15770),(1230,18110),(2290,19420),(3480,9270),(5120,11910))
AMPS=(.024,.017)
PHASES=(.29,-.41)
SETTLE=2048
WINDOW=4800
TAIL=512


def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    return np.vstack((np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES]),
                      np.zeros((TAIL,6))))


def measure(directory,path72,path74):
    if checked_source(directory)["observed_contact_count"]!=176:raise ValueError("Original declared source coverage differs.")
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(BOUNDARIES,(12,15)));freq=sorted(f for fs in TONES for f in fs)
    actual=ac_responses({f"{i}-{d}":deck(m74,m72,(True,)*6,d+1,rail,source_ohm=b[0],loads=b[1:])
                         for i,(b,rail) in enumerate(cases) for d in range(6)},freq,probes=PROBES)
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW];rows=[];hosts=[]
    for i,(b,rail) in enumerate(cases):
        raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-adder-kernels.js');
const h=require('./web/scoped-adder-runtime.js');const p=JSON.parse(fs.readFileSync(0,'utf8'));
const a=h.render(p.id,p.x),b=h.render(p.id,p.x,p.blocks);
if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Block continuity differs');
if(JSON.stringify(a)!==JSON.stringify(h.render(p.id,p.x)))throw Error('Reset differs');
console.log(JSON.stringify(a));
'''],input=json.dumps({"id":profile_id(rail,b),"x":x.tolist(),"blocks":[1,7,31,len(x)-39]}).encode(),cwd=ROOT,timeout=60)
        y=np.asarray(json.loads(raw))
        if y.shape!=(len(x),2) or not np.isfinite(y).all():raise ValueError("Invalid actual joint runtime.")
        coeff=w@y[SETTLE:SETTLE+WINDOW]
        hosts.append({"rail_v":rail,"boundary":b,"reset_exact":True,"partition_exact":True,
                      "peak_output_v":float(np.max(abs(y))),"tail64_v":float(np.max(abs(y[-64:]))),"latency_samples":64})
        for d,fs in enumerate(TONES):
            ref=np.asarray(actual[f"{i}-{d}"])
            for f in fs:
                k=freq.index(f);a=drive[k,d]
                if abs(a)<.008 or max(abs(drive[k,j]) for j in range(6) if j!=d)>1e-12:raise ValueError("Tone separation differs.")
                for j,port in enumerate(("out1","out2")):
                    active=j==d//3
                    v=coeff[k,j]/a*np.exp(2j*np.pi*f*64/BASE)
                    rows.append({"rail_v":rail,"boundary":b,"driver":d,"port":port,"active":active,"hz":f,
                                 **verdict(v,ref[k,j],active)})
    return {"scope":"actual_browser_compatible_js_causal_runtime_independent_translated_signal_only",
            "rate":BASE,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,
            "settle_samples":SETTLE,"window_samples":WINDOW,"tail_samples":TAIL,"hosts":hosts,"observations":rows,
            "executed_in":"Node JavaScript runtime, not browser","whole_circuit_DSP_qualified":False,
            "actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
