"""Actual selected coherent C++ wide-state simultaneous signal comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_coherent_discrete import source,candidates,PORTS,PROBES,FRACTIONS,FIXTURES,LOADS,expand,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

RATE=384000
TONES=((170,2470,14330),(720,8100,19370))
AMP=(.1,.06,.04)
SETTLE=3*RATE
WINDOW=38400
TAIL=4096
MODES=("native_float","wide_float_literals","wide_decimal_literals")
HOST='''#include <iostream>
#include <fstream>
#include "circuit.h"
int main(int argc,char** argv){
std::ifstream input(argv[1],std::ios::binary);if(!input)return 2;
Circuit_route_type c;Circuit_route_init(c);
double x[2];while(input.read(reinterpret_cast<char*>(x),sizeof(x))){
Circuit_route(c,x[0],x[1]);
double a[8]={'''+",".join(f"Circuit_route_ret_{j}(c)" for j in range(8))+'''};
std::cout.write(reinterpret_cast<const char*>(a),sizeof(a));
}
if(input.gcount()!=0||!input.eof()||!std::cout)return 3;
}
'''


def stimulus():
    t=np.arange(SETTLE+WINDOW)/RATE
    # Smooth causal onset, then a full 3 s settling interval.
    ramp=np.minimum(1.,t/.1)
    ramp=.5-.5*np.cos(np.pi*ramp)
    x=np.column_stack([ramp*sum(a*np.sin(2*np.pi*f*t) for a,f in zip(AMP,fs)) for fs in TONES])
    return np.vstack((x,np.zeros((TAIL,2))))


def capture(src,x):
    if sys.byteorder!="little" or x.dtype!=np.float64:raise ValueError("Require explicit little endian binary64 fixture.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(src)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(w/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        (w/"host.cpp").write_text(HOST);p=w/"inputs.bin";p.write_bytes(x.tobytes())
        results,ids={},{}
        for mode in MODES:
            generated=raw if mode=="native_float" else {k:widen(v,mode=="wide_float_literals") for k,v in raw.items()}
            for k,v in generated.items():(w/k).write_text(v)
            ids[mode]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                            "circuit.cpp","host.cpp","-o","host"],cwd=w,check=True,capture_output=True,timeout=30)
            payload=subprocess.check_output([w/"host",p],timeout=90)
            if payload!=subprocess.check_output([w/"host",p],timeout=90):raise ValueError("Exact repeated sustained trace differs.")
            trace=np.frombuffer(payload,dtype="<f8").reshape(len(x),8)
            if not np.isfinite(trace).all() or (mode=="native_float" and not np.array_equal(trace,trace.astype(np.float32).astype(float))):
                raise ValueError("Invalid actual capture.")
            results[mode]=trace[SETTLE:SETTLE+WINDOW].copy()
        return results,ids


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    q=FRACTIONS[0];rail=12;fixture=FIXTURES[1]
    f=sorted(hz for fs in TONES for hz in fs);mapped=[float(RATE/np.pi*np.tan(np.pi*hz/RATE)) for hz in f]
    grid=sorted(set(f)|set(mapped))
    actual=ac_responses({str(d):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fixture) for d in range(2)},grid,probes=PROBES)
    src=source(fits,rail,q,fixture,RATE);x=stimulus();traces,ids=capture(src,x)
    t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(f)/RATE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW];coeff={k:w@v for k,v in traces.items()}
    rows=[]
    for drv,fs in enumerate(TONES):
        ref=expand(np.asarray(actual[str(drv)]))
        for hz in fs:
            k=f.index(hz);d=drive[k,drv]
            if abs(d)<.01 or abs(drive[k,1-drv])>1e-12:raise ValueError("Input tone isolation differs.")
            for side in range(2):
                active=side==drv
                for p,port in enumerate(PORTS):
                    row={"driver":drv,"side":side,"active":active,"port":port,"hz":hz,"mapped_hz":mapped[k]}
                    for mode,v in coeff.items():
                        for crit,r in (("nominal",hz),("mapped",mapped[k])):
                            target=ref[side][grid.index(r),p]
                            row[mode+"_"+crit]=verdict(v[k,side*4+p]/d,target,active)
                    rows.append(row)
    return {"scope":"selected_actual_internal_rate_simultaneous_sustained_precision_observation",
            "rate":RATE,"tones_hz":TONES,"amplitudes_v":AMP,"settle_samples":SETTLE,"window_samples":WINDOW,
            "causal_onset_seconds":.1,"source_sha256":sha256(src.encode()).hexdigest(),"generated_sha256":ids,
            "host_sha256":sha256(HOST.encode()).hexdigest(),"reset_exact":True,
            "rows":rows,"refit":False,"actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
