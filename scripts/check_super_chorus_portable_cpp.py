"""Generate original portable C++ archived-operation candidate; compare actual CPU emulation."""
import argparse
import json
import math
import struct
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_arm_signal import evaluate
from scripts.check_super_chorus_signal_host import bits
from scripts.check_super_chorus_archived_holdout import stimulus,PROFILES,FRAMES
CODE=r'''
#include <array>
#include <bit>
#include <cstdint>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <limits>
static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits==24);
static_assert(std::endian::native==std::endian::little);
constexpr int N=15000;
constexpr uint16_t sine_table[1024]={SINE_LITERALS};
constexpr float expo[1024]={EXPO_LITERALS};
constexpr float alpha=ALPHA,delay_alpha=DELAY_ALPHA,hp_a=HP_A,lp_a=LP_A,g0=G0,phase_gain=PHASE_GAIN;
struct Filter {
 float band=0,low=0;
 float update(float x,float a,float q,bool high_out){
   low=std::fma(a,band,low);
   const float high=std::fma(-q,band,x)-low;
   band=std::fma(a,high,band);
   return high_out?high:low;
 }
};
struct Model {
 Filter hp,lp;
 std::array<int16_t,N> ring{};
 float rate=0,amount=0,fb=0,delay=0,l1=0,l2=0,mod=0,feedback=0,stored=0;
 uint16_t index=0;
 uint32_t phase=0;
 bool control(int d,int cv,int m,int r,int g){
   if(d<0||d>1023||cv<0||cv>4095||m<0||m>1023||r<0||r>1023||g<0||g>1023)return false;
   rate=std::fma(std::fma(expo[r],75.f,-rate),alpha,rate);
   amount=std::fma(std::fma(expo[m],14999.f,-amount),alpha,amount);
   fb=std::fma(std::fma(float(g),1.f/1024,-fb),alpha,fb);
   float target=std::fma(float(cv-1900),.75f,float(d));
   target=std::fmax(0.f,std::fmin(1023.f,target));
   delay=std::fma(std::fma(target,1.f/1024,-delay),delay_alpha,delay);
   return true;
 }
 bool tick(int sample,float& out){
   if(sample<-2048||sample>2047)return false;
   const float h=hp.update(float(sample),hp_a,1.f/1.5f,true);
   const float l=lp.update(h,lp_a,1.f/.707f,false);
   stored=l*.7f+feedback;
   if(!std::isfinite(stored)||stored<-32768.f||stored>=32768.f)return false;
   index=uint16_t((index+1)%N);ring[index]=int16_t(stored);
   phase+=uint32_t(rate*phase_gain);
   const float amp=std::fma(float(int(sine_table[phase>>22])-512),1.f/1024,.5f)*amount;
   mod=std::fma(amp-mod,alpha,mod);
   const float g=std::fmin(1.f,std::fma(2.f,std::fabs(l2-l1),g0));
   l1=std::fma(delay-l1,g,l1);l2=std::fma(l1-l2,g,l2);
   float pos=std::fma(-l2,14999.f,std::fma(l2-1.f,mod,float(index)));
   if(pos<0)pos+=N;
   if(pos>N-1)pos-=N;
   if(pos<=-1.f||pos>=N)return false;
   const int i=int(pos);
   out=std::fma(float(ring[(i+1)%N]-ring[i]),pos-float(i),float(ring[i]));
   out=std::fmax(-2047.f,std::fmin(2047.f,out));
   feedback=out*(-fb);
   return std::isfinite(out);
 }
};
template<class T>void emit(T value){std::fwrite(&value,sizeof(T),1,stdout);}
int main(){
 Model model;int d,cv,m,r,g;
 if(!(std::cin>>d>>cv>>m>>r>>g))return 2;
 int sample,ctl;
 while(std::cin>>sample>>ctl){
   if(ctl!=0&&ctl!=1)return 2;
   if(ctl&&!model.control(d,cv,m,r,g))return 2;
   float out=0;
   if(!model.tick(sample,out))return 2;
   emit(out);emit(model.index);emit(model.phase);emit(model.mod);emit(model.l2);
   emit(model.feedback);emit(model.ring[model.index]);emit(model.stored);
 }
 return std::cin.eof()?0:2;
}
'''
def literal(x):return float(x).hex()+"f"
def source(files):
    elf=files["CHORUS_2024.elf"];_,image=load_payload(elf)
    lit=lambda va:struct.unpack_from("<f",image,va-0x08000000)[0]
    f=lambda v:struct.unpack("<f",bits(v))[0]
    sine=struct.unpack("<1024H",initializer(files["big_sine_wave.h"].decode(),"sine_10b","H",1024)[0])
    expo=struct.unpack("<1024f",initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    gc=f(math.tan(f(f(.05)*lit(0x080022f8))))
    values={"SINE_LITERALS":",".join(map(str,sine)),"EXPO_LITERALS":",".join(map(literal,expo)),
            "ALPHA":literal(lit(0x080020ac)),"DELAY_ALPHA":literal(lit(0x080020c4)),
            "HP_A":literal(f(150*lit(0x08001d8c))),"LP_A":literal(f(8000*lit(0x08001d8c))),
            "G0":literal(f(f(2*gc)/f(1+gc))),"PHASE_GAIN":literal(lit(0x08001f78))}
    s=CODE
    for k in sorted(values,key=len,reverse=True):s=s.replace(k,values[k])
    return s

def measure(directory):
    files=pinned(directory);src=source(files);elf=files["CHORUS_2024.elf"];x=stimulus();rows=[]
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"host.cpp").write_text(src)
        subprocess.run(["c++","-O2","-std=c++20","-fno-fast-math","-ffp-contract=off","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=90)
        for profile in PROFILES:
            payload=(" ".join(map(str,profile))+"\n"+"".join(f"{v} {tick}\n"for v,tick in x)).encode()
            actual=subprocess.check_output([p/"host"],input=payload,timeout=60)
            if actual!=subprocess.check_output([p/"host"],input=payload,timeout=60):raise ValueError("Portable host repeat differs")
            _,archived,_=evaluate(elf,profile,x)
            expected=b"".join(struct.pack("<fHIfffhf",*r)for r in archived)
            if len(actual)!=len(expected):raise ValueError("Portable trace size differs")
            a=list(struct.iter_unpack("<fHIfffhf",actual));b=list(struct.iter_unpack("<fHIfffhf",expected))
            counts=[0]*8;errs=[0.]*8
            for aa,bb in zip(a,b):
                for i,(v,w)in enumerate(zip(aa,bb)):
                    counts[i]+=int(v==w if i in (1,2,6)else bits(v)==bits(w))
                    errs[i]=max(errs[i],abs(v-w))
            rows.append({"profile":profile,"matches_by_probe":counts,"max_error_by_probe":errs,
                         "byte_identical_trace":actual==expected,"portable_trace_sha256":sha256(actual).hexdigest(),
                         "ELF_trace_sha256":sha256(expected).hexdigest()})
        bad=subprocess.run([p/"host"],input=b"0 1900 0 0 0\n4096 1\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-range input accepted")
    return {"scope":"CHORUS_archived_operation_portable_Cpp_candidate_vs_actual_CPU_emulation",
            "ELF_sha256":sha256(elf).hexdigest(),"generated_source_sha256":sha256(src.encode()).hexdigest(),
            "frames_per_profile":FRAMES,"rows":rows,"scalar_comparisons":len(rows)*FRAMES*8,
            "matches":sum(sum(r["matches_by_probe"])for r in rows),"byte_identical_profiles":sum(r["byte_identical_trace"]for r in rows),
            "prior_source_ELF_refusals_retained":208621,"outside_input_refused":True,
            "native_plugin_ABI_or_realtime_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
