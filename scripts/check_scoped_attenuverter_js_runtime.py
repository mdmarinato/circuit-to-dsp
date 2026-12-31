"""Independent analog holdout through actual browser-compatible fixed JS runtime."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key,BASE,FACTOR
from scripts.export_scoped_attenuverter_source import profile_id
from scripts.check_len_attenuverter_host import source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,vendor_deck,ac_responses,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_simultaneous import verdict

TONES=((570,19130),(1930,16870))
AMPS=(.025,.015)
PHASES=(.31,-.22)
SETTLE=4096
WINDOW=4800

def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    return np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])

def measure(directory,model_path):
    bank=source_bank();audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    freq=sorted(f for fs in TONES for f in fs);profiles=bank["profiles"]
    ref=ac_responses({f"{i}-{d}":vendor_deck(model,tuple(v["mask"]),tuple(v["gain_fraction"]),d,v["rail_v"])
        for i,v in enumerate(profiles) for d in (1,2)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:];rows=[];hosts=[]
    for i,v in enumerate(profiles):
        rail,mask,frac=profile_key(v);identifier=profile_id((rail,mask,frac))
        raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-attenuverter-kernels.js');
const h=require('./web/scoped-attenuverter-runtime.js');
const {id,x}=JSON.parse(fs.readFileSync(0,'utf8'));const profile=globalThis.scopedAttenuverterKernelBank.profiles[id];
const y=h.render(id,x),repeat=h.render(id,x),block=h.render(id,x,[1,127,2048,x.length-2176]);
if(JSON.stringify(y)!==JSON.stringify(repeat)||JSON.stringify(y)!==JSON.stringify(block))throw Error('Reset or block continuity differs.');
console.log(JSON.stringify({y,source:profile.sourceSha256,js:profile.jsSha256}));
'''],input=json.dumps({"id":identifier,"x":x.tolist()}).encode(),cwd=ROOT,timeout=30)
        actual=json.loads(raw);y=np.asarray(actual["y"])
        if y.shape!=(len(x),2) or not np.isfinite(y).all() or actual["source"]!=v["original_identity"]["source_sha256"]:
            raise ValueError("Exact static runtime output/source differs.")
        coeff=w@y[SETTLE:];hosts.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"source_sha256":actual["source"],
                         "js_sha256":actual["js"],"repeat_exact":True,"block_exact":True,"peak_output_v":float(np.max(abs(y)))})
        for d,fs in enumerate(TONES):
            target=np.asarray(ref[f"{i}-{d+1}"])
            for hz in fs:
                k=freq.index(hz);a=drive[k,d]
                if abs(a)<.007 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                for j in range(2):
                    u1=mask[0] and d==0;u2=(d==1) if mask[1] else u1
                    active=bool(u1 if j==0 else u2 or (u1 and not mask[2]))
                    value=coeff[k,j]/a*np.exp(2j*np.pi*hz*64/BASE)
                    rows.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"driver":d+1,"output":j+1,
                                 "hz":hz,"active":active,**verdict(value,target[k,j],active)})
    return {"scope":"actual_static_js_attenuverter_independent_translated_signal_only",
            "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"tones_hz":TONES,"amplitudes_v":AMPS,
            "phase_rad":PHASES,"settle_samples":SETTLE,"window_samples":WINDOW,"limits_db_deg":LIMITS,
            "idle_limit_v_per_unit":IDLE_LIMIT,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
