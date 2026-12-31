"""Actual causal widened 48 kHz host with independent multitone/block input."""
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
from scripts.check_len_mixer2_causal_wide_host import harness,BASE,FACTOR,MODES,FREQS as HOST_FREQS, WIDE
from scripts.check_len_mixer2_feedback_multitone import TONES as INTERNAL_TONES
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates,RATE,FIT,FREQS as PRIOR_FREQS
from scripts.check_len_mixer2_discrete import joint_source,verdict
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS

TONES=((170,7970),(620,10830),(1140,13570),(2480,15130),(4620,17910),(7380,19540))
AMPS=(.10,.055)
PHASES=(.17,-.61)
SETTLE=512
WINDOW=4800
TAIL=512
BLOCKS=(1,7,31,128,257)


def block_harness():
    body=harness()
    start="int main(int argc,char**argv){"
    if body.count(start)!=1:raise ValueError("Host main seam differs.")
    return body.split(start)[0]+r'''int main(int argc,char**argv){
 if(argc!=5)return 2;
 int mode=std::stoi(argv[2]),wire=std::stoi(argv[3]),blocks=std::stoi(argv[4]);
 if(mode<0||mode>2||wire<-1||wire>5||blocks<0||blocks>1)return 3;
 std::ifstream input(argv[1],std::ios::binary);if(!input)return 4;
 Host host;
 constexpr int sizes[5]={1,7,31,128,257};
 int i=0;std::array<std::array<double,6>,16384> x;
 while(input){
   int count=blocks?sizes[i++%5]:16384;
   input.read(reinterpret_cast<char*>(x.data()),count*6*sizeof(double));
   auto bytes=input.gcount();
   if(bytes%(6*sizeof(double)))return 5;
   for(size_t n=0;n<static_cast<size_t>(bytes)/(6*sizeof(double));n++){
     auto output=host.process(x[n].data(),mode,wire);
     if(!std::isfinite(output[0])||!std::isfinite(output[1]))return 6;
     std::cout.write(reinterpret_cast<const char*>(output.data()),2*sizeof(double));
   }
 }
 if(!input.eof()||!std::cout)return 7;
}
'''


def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for f,a,p in zip(fs,AMPS,PHASES)) for fs in TONES])
    return np.vstack([x,np.zeros((TAIL,6))])


def capture(source,x):
    if sys.byteorder!="little" or x.dtype!=np.float64 or x.ndim!=2 or x.shape[1]!=6:
        raise ValueError("Require native little-endian six-channel binary64 fixture.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(source)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h")
        raw={name:(w/name).read_text() for name in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:
            raise ValueError("Unexpected generated scalar implementation.")
        host=block_harness();(w/"host.cpp").write_text(host)
        files=[]
        for drv in range(-1,6):
            a=x if drv==-1 else np.zeros_like(x)
            if drv!=-1:a[:,drv]=x[:,drv]
            p=w/f"input-{drv}.bin";p.write_bytes(a.tobytes());files.append(p)
        results,ids={},{}
        for name in WIDE:
            generated={k:widen(v,name=="wide_float_literals") for k,v in raw.items()}
            for k,v in generated.items():(w/k).write_text(v)
            ids[name]={k:sha256(v.encode()).hexdigest() for k,v in generated.items()}
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                            "circuit.cpp","host.cpp","-o","host"],cwd=w,check=True,capture_output=True,timeout=30)
            variants={}
            for mode,policy in enumerate(MODES):
                def execute(drv,wire=-1,blocked=False):
                    raw=subprocess.check_output([w/"host",files[drv+1],str(mode),str(wire),str(int(blocked))],timeout=30)
                    arr=np.frombuffer(raw,dtype="<f8").reshape(len(x),2)
                    if not np.isfinite(arr).all() or (policy=="external_feedback" and not np.array_equal(arr,arr.astype(np.float32).astype(float))):
                        raise ValueError("Invalid exact host output.")
                    return arr
                joint=execute(-1);partition=execute(-1,blocked=True)
                if not np.array_equal(joint,partition) or not np.array_equal(joint,execute(-1)):
                    raise ValueError("Compiled partition/reset changed actual state.")
                solo=[execute(drv) for drv in range(6)]
                wire=[execute(drv,wire=drv) for drv in range(6)]
                variants[policy]=(joint,solo,wire)
            results[name]=variants
        return results,ids


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:
        raise ValueError("Original source topology differs.")
    fits=qualified_candidates();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    freq=sorted(f for fs in TONES for f in fs)
    prior=json.loads(FIT.read_text())
    used=set(PRIOR_FREQS)|set(HOST_FREQS)|set(prior["training_hz"])|set(prior["holdout_hz"])|set(prior["independent_hz"])|{f for fs in INTERNAL_TONES for f in fs}
    if len(set(freq))!=12 or set(freq)&used:raise ValueError("Require new disjoint external host tones.")
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW]
    align=np.exp(2j*np.pi*np.asarray(freq)*64/BASE)
    hosts,rows=[],[]
    for i,(rail,q,patched) in enumerate(cases):
        source=joint_source(fits,rail,q,patched,RATE)
        traces,ids=capture(source,x)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        stats={};coeff={}
        for name,modes in traces.items():
            stats[name]={};coeff[name]={}
            for mode,(joint,solo,wire) in modes.items():
                stats[name][mode]={"superposition_peak_v":float(np.max(abs(joint-sum(solo)))),
                                   "tail64_v":float(np.max(abs(joint[-64:]))),
                                   "block_partition_exact":True,"reset_exact":True}
                coeff[name][mode]=(w@joint[SETTLE:SETTLE+WINDOW],
                                   [w@v[SETTLE:SETTLE+WINDOW] for v in solo],
                                   [w@v[SETTLE:SETTLE+WINDOW] for v in wire])
        hosts.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),
                      "generated_sha256":ids,"host_sha256":sha256(block_harness().encode()).hexdigest(),"statistics":stats})
        for drv,fs in enumerate(TONES):
            target=np.asarray(actual[f"{i}-{drv}"])
            for f in fs:
                k=freq.index(f);d=drive[k,drv]
                if abs(d)<.02 or max(abs(drive[k,u]) for u in range(6) if u!=drv)>1e-12:
                    raise ValueError("Input tone is not independent.")
                for j,port in enumerate(("out1","out2")):
                    active=(rail,q,patched,drv,port) in fits
                    row={**common,"driver":drv,"port":port,"active":active,"hz":f}
                    for name,modes in coeff.items():
                        for mode,(joint,solo,wire) in modes.items():
                            ref=wire[drv][k,j]
                            if abs(ref)<.02:raise ValueError("Missing wire tone.")
                            for kind,z in (("joint",joint[k,j]),("solo",solo[drv][k,j])):
                                row[name+"_"+mode+"_"+kind+"_absolute"]=verdict(z/d*align[k],target[k,j],active)
                                row[name+"_"+mode+"_"+kind+"_wire_relative"]=verdict(z/ref if active else z/d,target[k,j],active)
                    rows.append(row)
    return {"scope":"actual_widened_48k_causal_independent_multitone_and_partition_open_detector",
            "base_rate":BASE,"factor":FACTOR,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,
            "settle_samples":SETTLE,"window_samples":WINDOW,"tail_samples":TAIL,"blocks":BLOCKS,
            "output_policies":MODES,"transport":"exact_little_endian_binary64_and_binary32_widened","refit":False,
            "hosts":hosts,"observations":rows,"actual_detector_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
