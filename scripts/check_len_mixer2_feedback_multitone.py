"""Actual compiled widened mixer with six simultaneous independent inputs.

This is an internal-rate AC-deviation benchmark, not a real-time host,
audio recording, physical device, or plugin test.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates,RATE,FIT,FREQS
from scripts.check_len_mixer2_discrete import joint_source,verdict
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_output_floor import WIDE
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS

TONES=((130,8870),(570,11230),(1030,14030),(2010,15970),(4090,18290),(6750,19730))
AMPS=(.10,.055)
PHASES=(.17,-.61)
SETTLE=4096
WINDOW=38400
TAIL=4096
HOST='''#include <iostream>
#include <fstream>
#include "circuit.h"
struct OutputFeedback {
    double residual = 0.;
    float sample(double value) {
        const double adjusted = value + residual;
        const float output = static_cast<float>(adjusted);
        residual = adjusted - static_cast<double>(output);
        return output;
    }
};
int main(int argc,char** argv){
    std::ifstream input(argv[1],std::ios::binary);
    if(!input)return 2;
    Circuit_route_type c;Circuit_route_init(c);
    OutputFeedback o1,o2;
    double x[6];
    while(input.read(reinterpret_cast<char*>(x),sizeof(x))){
        Circuit_route(c,x[0],x[1],x[2],x[3],x[4],x[5]);
        const double a=Circuit_route_ret_0(c),b=Circuit_route_ret_1(c);
        const double out[4]={a,b,o1.sample(a),o2.sample(b)};
        std::cout.write(reinterpret_cast<const char*>(out),sizeof(out));
    }
    if(input.gcount()!=0 || !input.eof() || !std::cout)return 3;
}
'''


def stimulus():
    t=np.arange(SETTLE+WINDOW)/RATE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for f,a,p in zip(fs,AMPS,PHASES)) for fs in TONES])
    return np.vstack([x,np.zeros((TAIL,6))])


def render_inputs(source, x):
    if sys.byteorder!="little" or x.dtype!=np.float64 or x.ndim!=2 or x.shape[1]!=6 or not np.isfinite(x).all():
        raise ValueError("Require finite native little-endian binary64 six-channel input.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(w/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        (w/"host.cpp").write_text(HOST)
        files=[]
        for driver in range(-1,6):
            a=x if driver==-1 else np.zeros_like(x)
            if driver!=-1:a[:,driver]=x[:,driver]
            p=w/f"input-{driver}.bin";p.write_bytes(a.tobytes());files.append(p)
        results,hashes={},{}
        for name in WIDE:
            generated={k:widen(v,name=="wide_float_literals") for k,v in raw.items()}
            for key,value in generated.items():(w/key).write_text(value)
            hashes[name]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off",
                            "-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                           cwd=w,check=True,capture_output=True,timeout=30)
            payloads=[subprocess.check_output([w/"host",p],timeout=30) for p in files]
            if payloads[0]!=subprocess.check_output([w/"host",files[0]],timeout=30):
                raise ValueError("Exact multitone reset mismatch.")
            traces=[np.frombuffer(v,dtype="<f8").reshape(len(x),4) for v in payloads]
            if any(not np.isfinite(v).all() or not np.array_equal(v[:,2:],v[:,2:].astype(np.float32).astype(float)) for v in traces):
                raise ValueError("Invalid exact output capture.")
            results[name]=(traces[0],traces[1:])
        return results,hashes


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:
        raise ValueError("Original source topology differs.")
    fits=qualified_candidates();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    freq=sorted(f for fs in TONES for f in fs)
    prior=json.loads(FIT.read_text())
    if len(set(freq))!=12 or set(freq)&(set(FREQS)|set(prior["training_hz"])|set(prior["holdout_hz"])|set(prior["independent_hz"])):
        raise ValueError("Require a new disjoint simultaneous stimulus grid.")
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW)
    w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/RATE,t))/WINDOW
    input_coeff=w@x[SETTLE:SETTLE+WINDOW]
    rows,hosts=[],[]
    for i,(rail,q,patched) in enumerate(cases):
        source=joint_source(fits,rail,q,patched,RATE)
        traces,hashes=render_inputs(source,x)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        stats={};coeffs={}
        for name,(joint,solo) in traces.items():
            stats[name]={"wide_superposition_peak_v":float(np.max(abs(joint[:,:2]-sum(v[:,:2] for v in solo)))),
                         "scalar_superposition_peak_v":float(np.max(abs(joint[:,2:]-sum(v[:,2:] for v in solo)))),
                         "wide_final64_peak_v":float(np.max(abs(joint[-64:,:2]))),
                         "scalar_final64_peak_v":float(np.max(abs(joint[-64:,2:]))),"reset_exact":True}
            coeffs[name]=(w@joint[SETTLE:SETTLE+WINDOW], [w@v[SETTLE:SETTLE+WINDOW] for v in solo])
        hosts.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),"generated_sha256":hashes,
                      "host_sha256":sha256(HOST.encode()).hexdigest(),"statistics":stats})
        for drv,fs in enumerate(TONES):
            target=np.asarray(actual[f"{i}-{drv}"])
            for f in fs:
                k=freq.index(f);drive=input_coeff[k,drv]
                if abs(drive)<.02 or max(abs(input_coeff[k,d]) for d in range(6) if d!=drv)>1e-12:
                    raise ValueError("Input frequency not isolated.")
                for j,port in enumerate(("out1","out2")):
                    active=(rail,q,patched,drv,port) in fits
                    row={**common,"driver":drv,"port":port,"active":active,"hz":f}
                    for name,(joint,solo) in coeffs.items():
                        for observation,col in (("wide",j),("scalar",j+2)):
                            row[name+"_"+observation+"_joint"]=verdict(joint[k,col]/drive,target[k,j],active)
                            row[name+"_"+observation+"_solo"]=verdict(solo[drv][k,col]/drive,target[k,j],active)
                    rows.append(row)
    return {"scope":"actual_compiled_internal_rate_independent_multitone_open_detector",
            "rate":RATE,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,"settle_samples":SETTLE,
            "window_samples":WINDOW,"tail_samples":TAIL,"transport":"exact_little_endian_binary64_and_binary32_widened",
            "refit":False,"hosts":hosts,"observations":rows,"oversampled_host_qualified":False,
            "actual_detector_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
