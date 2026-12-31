"""Independent actual static JS six-observation translated signal holdout."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_bus_driver_portability import source_bank,key,BASE,FACTOR
from scripts.export_scoped_bus_driver_source import profile_id
from scripts.check_len_bus_driver_host import source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,vendor_deck,ac_responses,OUT_PROBES,LIMITS,IDLE_LIMIT,status,alias_check
TONES=((1130,17930),(2570,15170))
AMPS=(.025,.015)
PHASES=(.27,-.41)
SETTLE=4096
WINDOW=4800
def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    return np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])
def measure(directory,model_path):
    bank=source_bank();audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));freq=sorted(f for fs in TONES for f in fs);profiles=bank["profiles"]
    refs=ac_responses({f"{i}-{d}":vendor_deck(model,tuple(v["jack_patched"]),v["switch_closed"],d,v["source_ohm"],v["rail_v"])
          for i,v in enumerate(profiles) for d in (0,1)},freq,probes=OUT_PROBES)
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:];hosts=[];rows=[]
    for i,v in enumerate(profiles):
        rail,mask,closed,rs=key(v);identifier=profile_id(key(v))
        raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-bus-driver-kernels.js');
const h=require('./web/scoped-bus-driver-runtime.js');
const {id,x}=JSON.parse(fs.readFileSync(0,'utf8')),k=globalThis.scopedBusDriverKernelBank.profiles[id];
const y=h.render(id,x),repeat=h.render(id,x),block=h.render(id,x,[1,127,2048,x.length-2176]);
if(JSON.stringify(y)!==JSON.stringify(repeat)||JSON.stringify(y)!==JSON.stringify(block))throw Error('Reset or block continuity differs.');
console.log(JSON.stringify({y,source:k.sourceSha256,js:k.jsSha256}));
'''],input=json.dumps({"id":identifier,"x":x.tolist()}).encode(),cwd=ROOT,timeout=30)
        actual=json.loads(raw);y=np.asarray(actual["y"])
        if y.shape!=(len(x),6) or not np.isfinite(y).all() or not alias_check(y,closed) or actual["source"]!=v["original_identity"]["source_sha256"]:
            raise ValueError("Exact static runtime identity/terminal relation differs.")
        common={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs}
        hosts.append({**common,"source_sha256":actual["source"],"js_sha256":actual["js"],"repeat_exact":True,
                      "block_exact":True,"terminal_relation_exact":True,"peak_output_v":float(np.max(abs(y)))})
        coeff=w@y[SETTLE:]
        for d,fs in enumerate(TONES):
            ref=np.asarray(refs[f"{i}-{d}"])
            for hz in fs:
                k=freq.index(hz);a=drive[k,d]
                if abs(a)<.007 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                for j,port in enumerate(OUT_PROBES):
                    active=bool(mask[d] and ((j<4 and j//2==d) or (j>=4 and closed and j-4==d)))
                    value=coeff[k,j]/a*np.exp(2j*np.pi*hz*64/BASE)
                    rows.append({**common,"driver":d,"port":port,"hz":hz,"active":active,**status(value,ref[k,j],active)})
    return {"scope":"actual_static_js_bus_driver_independent_translated_signal_only","base_rate":BASE,"factor":FACTOR,
            "latency_samples":64,"ports":OUT_PROBES,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,
            "settle_samples":SETTLE,"window_samples":WINDOW,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "hosts":hosts,"observations":rows,"whole_circuit_DSP_qualified":False,"actual_power_qualified":False,
            "actual_vendor_model_qualified":False,"bus_interaction_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
