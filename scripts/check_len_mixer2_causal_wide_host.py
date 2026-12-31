"""Actual causal 48 kHz six-input/two-output widened C++ diagnostic.

Separate 8x FIR interpolator/decimator; wide, internal scalar feedback,
external scalar feedback. Neither modifies the frozen circuit fit.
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
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates,RATE,FIT,FREQS as PRIOR_FREQS
from scripts.check_len_mixer2_discrete import joint_source,verdict
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_output_floor import WIDE
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

BASE=48000
FACTOR=8
N=2048
FREQS=(95,385,820,2160,5430,9160,12840,17420,20000)
MODES=("wide","internal_feedback","external_feedback")


def harness():
    taps=direct.taps(FACTOR)
    literals=",".join(f"{v:.17e}" for v in taps)
    return f'''#include <array>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <fstream>
#include <cstring>
#include "circuit.h"
constexpr int L={FACTOR}, H={len(taps)};
constexpr double taps[H]={{{literals}}};
struct Feedback {{
 double r=0.;
 float sample(double x){{double adjusted=x+r; float out=static_cast<float>(adjusted);r=adjusted-static_cast<double>(out);return out;}}
}};
struct Host {{
 Circuit_route_type ctx;
 std::array<std::array<double,65>,6> xhist{{}};
 std::array<std::array<double,H>,2> yhist{{}};
 Feedback internal[2],external[2];
 int xi=0,yi=0;
 Host(){{Circuit_route_init(ctx);}}
 std::array<double,2> process(const double *x,int mode,int wire){{
  for(int j=0;j<6;j++)xhist[j][xi]=x[j];
  std::array<double,2> out{{}};
  for(int p=0;p<L;p++){{
   double in[6]={{0,0,0,0,0,0}};
   for(int k=p;k<H;k+=L){{int index=(xi-(k-p)/L+65)%65;
    for(int j=0;j<6;j++)in[j]+=L*taps[k]*xhist[j][index];}}
   std::array<double,2> y;
   if(wire>=0)y={{in[wire],in[wire]}};
   else{{Circuit_route(ctx,in[0],in[1],in[2],in[3],in[4],in[5]);y={{Circuit_route_ret_0(ctx),Circuit_route_ret_1(ctx)}};}}
   for(int j=0;j<2;j++)yhist[j][yi]=mode==1?internal[j].sample(y[j]):y[j];
   if(p==0)for(int k=0;k<H;k++)for(int j=0;j<2;j++)out[j]+=taps[k]*yhist[j][(yi-k+H)%H];
   yi=(yi+1)%H;
  }}
  if(mode==2)for(int j=0;j<2;j++)out[j]=external[j].sample(out[j]);
  xi=(xi+1)%65;return out;
 }}
}};
int main(int argc,char**argv){{
 if(argc!=4)return 2;
 int mode=std::stoi(argv[2]),wire=std::stoi(argv[3]);
 if(mode<0||mode>2||wire<-1||wire>5)return 3;
 std::ifstream input(argv[1],std::ios::binary);if(!input)return 4;
 Host host;double x[6];
 while(input.read(reinterpret_cast<char*>(x),sizeof(x))){{
  auto out=host.process(x,mode,wire);
  if(!std::isfinite(out[0])||!std::isfinite(out[1]))return 5;
  std::cout.write(reinterpret_cast<const char*>(out.data()),sizeof(double)*2);
 }}
 if(input.gcount()!=0||!input.eof()||!std::cout)return 6;
}}
'''


def capture(source,n=N):
    if sys.byteorder!="little":raise ValueError("Require explicit little-endian output transport.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(w/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        host=harness();(w/"host.cpp").write_text(host)
        files=[]
        for drv in range(6):
            x=np.zeros((n,6),dtype="<f8");x[0,drv]=1.
            p=w/f"input-{drv}.bin";p.write_bytes(x.tobytes());files.append(p)
        result,identities={},{}
        for name in WIDE:
            generated={k:widen(v,name=="wide_float_literals") for k,v in raw.items()}
            for k,v in generated.items():(w/k).write_text(v)
            identities[name]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                            "circuit.cpp","host.cpp","-o","host"],cwd=w,check=True,capture_output=True,timeout=30)
            modes={}
            for mode,policy in enumerate(MODES):
                def execute(drv,wire):
                    raw=subprocess.check_output([w/"host",files[drv],str(mode),str(wire)],timeout=30)
                    arr=np.frombuffer(raw,dtype="<f8").reshape(n,2)
                    if not np.isfinite(arr).all() or (policy=="external_feedback" and not np.array_equal(arr,arr.astype(np.float32).astype(float))):
                        raise ValueError("Invalid actual host output.")
                    return arr
                traces=np.stack([execute(drv,-1) for drv in range(6)])
                wire=np.stack([execute(drv,drv) for drv in range(6)])
                if not np.array_equal(traces[0],execute(0,-1)):
                    raise ValueError("Host reset mismatch.")
                if not np.array_equal(wire,np.broadcast_to(wire[0:1],wire.shape)) or not np.array_equal(wire[:,:,0],wire[:,:,1]):
                    raise ValueError("Independent wire routes differ.")
                if np.argmax(abs(wire[0,:,0]))!=direct.DELAY:
                    raise ValueError("Actual wire delay differs.")
                modes[policy]=(traces,wire)
            result[name]=modes
        return result,identities


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:
        raise ValueError("Original source topology differs.")
    fits=qualified_candidates();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    prior=json.loads(FIT.read_text())
    overlap=set(FREQS)&(set(PRIOR_FREQS)|set(prior["training_hz"])|set(prior["holdout_hz"])|set(prior["independent_hz"]))
    if overlap!={20000}:raise ValueError("Require eight new frequencies and known 20 kHz control.")
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},FREQS,probes=("out1","out2"))
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    align=direct.alignment(FREQS,FACTOR)
    impulse=np.zeros(N);impulse[0]=1.
    oracle=poly.decimate(poly.interpolate(impulse,FACTOR),FACTOR)
    rows,hosts=[],[]
    for i,(rail,q,patched) in enumerate(cases):
        source=joint_source(fits,rail,q,patched,RATE)
        captures,hashes=capture(source)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        stat={}
        for name,modes in captures.items():
            stat[name]={policy:{"wire_delay_samples":int(np.argmax(abs(wire[0,:,0]))),
                               "wire_oracle_peak_v":float(np.max(abs(wire[0,:,0]-oracle))),
                               "final64_peak_v":float(np.max(abs(traces[:,-64:,:]))),
                               "reset_exact":True} for policy,(traces,wire) in modes.items()}
        hosts.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),
                      "generated_sha256":hashes,"host_sha256":sha256(harness().encode()).hexdigest(),"statistics":stat})
        for drv in range(6):
            target=np.asarray(actual[f"{i}-{drv}"])
            for j,port in enumerate(("out1","out2")):
                active=(rail,q,patched,drv,port) in fits
                for k,f in enumerate(FREQS):
                    row={**common,"driver":drv,"port":port,"active":active,"hz":f}
                    for name,modes in captures.items():
                        for policy,(trace,wire) in modes.items():
                            z=angle[k]@trace[drv,:,j];w=angle[k]@wire[drv,:,j]
                            if abs(w)<1e-15:raise ValueError("Missing wire reference.")
                            row[name+"_"+policy+"_absolute"]=verdict(z*align[k],target[k,j],active)
                            row[name+"_"+policy+"_wire_relative"]=verdict(z/w if active else z,target[k,j],active)
                    rows.append(row)
    taps=direct.taps(FACTOR)
    return {"scope":"actual_causal_widened_cpp_48k_mixer_open_detector",
            "base_rate":BASE,"factor":FACTOR,"internal_rate":RATE,"frequency_hz":FREQS,"prior_grid_control_hz":sorted(overlap),"impulse_samples":N,
            "taps_sha256":sha256(taps.astype("<f8").tobytes()).hexdigest(),"refit":False,
            "output_policies":MODES,"hosts":hosts,"observations":rows,"actual_detector_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
