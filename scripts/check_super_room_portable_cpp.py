"""Portable C++ candidate compared to actual archived ROOM trace hashes."""
import argparse
import json
import struct
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_room_arm_signal import PROFILES as FIXED,input_sample
from scripts.check_super_room_arm_dynamic import PROFILES as DYNAMIC,events
from scripts.check_super_chorus_signal_host import f

CPP=r'''
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
static_assert(std::endian::native==std::endian::little);
static_assert(sizeof(float)==4 && std::numeric_limits<float>::is_iec559);
template<class T> T read(){T v; if(fread(&v,sizeof(v),1,stdin)!=1)std::exit(3);return v;}
template<class T> void put(T v){if(fwrite(&v,sizeof(v),1,stdout)!=1)std::exit(4);}
constexpr int N=15000;
struct LFO { uint16_t raw=0; float out=0; uint32_t inc=0,phase=0;
  void tick(const std::array<uint16_t,1024>& sine,float hz){
    inc=uint32_t(80531.140625f*hz);phase+=inc;
    raw=sine[((phase>>22)+1)&1023];out=(int(raw)-512)/512.f;
  }
  void emit()const {put(raw);put(uint16_t(0));put(out);put(inc);put(phase);}
};
struct SVF {float low=0,high=0,band=0,d1=0,d2=0,freq,a,q;
  SVF(float hz,float quality):freq(hz),
  a(hz<=std::bit_cast<float>(uint32_t(0x459f3c54))?hz*std::bit_cast<float>(uint32_t(0x394dc876)):1.f),
  q(1.f/std::max(.5f,quality)){}
  void tick(float x){low=std::fma(a,d1,d2);high=std::fma(-d1,q,x)-low;band=std::fma(a,high,d1);d1=band;d2=low;}
  void emit()const{for(float v:{low,high,band,d1,d2,freq,a,q})put(v);}
};
struct Room {
  std::array<int16_t,N> ring{}; std::array<LFO,4> lfos{};
  SVF hp{250.f,.8f},lp{2500.f,.8f};
  uint16_t wr=0,idx=0; float size,fbpot,feedback=0,maximum=0,smooth=0,hppot=0,lppot=0;
  std::array<float,7> times; std::array<uint16_t,7> wi{}; std::array<int16_t,7> ws{};int writes=0;
  Room(float sz,float fb,float h,float l,std::array<float,7> t):size(sz),fbpot(fb),times(t){hp.a=h;lp.a=l;}
  float ap(float delay,float x,float mod){
    const float step=delay*32.f,frac=step*mod;
    if(frac<0.f||frac>N)std::exit(5);
    const int ip=int(frac),j=(wr+ip)%N,k=int(float(wr)+step)%N;
    const float z=std::fma(float(int(ring[(j+1)%N])-int(ring[j])),frac-float(ip),float(ring[j]));
    const float store=std::fma(-z,.5f,x),out=std::fma(store,.5f,z);
    if(!std::isfinite(store)||store<=-32769.f||store>=32768.f)std::exit(6);
    ring[wr]=int16_t(store);wi[writes]=wr;ws[writes++]=ring[wr];wr=uint16_t(k);return out;
  }
  void control(const std::array<float,1024>& e,uint16_t h,uint16_t l,uint16_t fb,uint16_t s){
    hppot=std::fma(e[h]-hppot,.03f,hppot);
    lppot=std::min(.9999f,std::fma(std::fma(e[l],1.05f,-lppot),.03f,lppot));
    fbpot=std::fma(std::fma(float(fb),-1.f/1024.f,-fbpot),.03f,fbpot);
    size=std::fma(e[uint16_t(float(s)*.9f)+102]-size,.001f,size);
    hp.a=hppot*.7f;lp.a=lppot;
  }
  void tick(const std::array<uint16_t,1024>& sine,float x,float noise,bool dynamic){
    constexpr std::array<float,4> freqs{2.2f,1.1f,5.4f,4.1f};
    for(int i=0;i<4;i++)lfos[i].tick(sine,freqs[i]);
    smooth=std::fma(noise-smooth,.01f,smooth);const float amt=size*.005f;
    wr=idx;idx=uint16_t((idx+N-1)%N);writes=0;
    for(int i=0;i<4;i++)x=ap(times[i],x,size);
    x=ap(times[4],x+feedback,std::fma(-lfos[0].out,amt,size));
    x=ap(times[5],x,size);x=ap(times[6],x,std::fma(-lfos[1].out,amt,size));
    hp.tick(x);lp.tick(hp.high);feedback=lp.low*fbpot;
    float out=std::clamp(lp.low,-2047.f,2047.f);maximum=std::max(maximum,out);
    for(float v:{out,feedback,maximum,smooth})put(v);put(wr);put(idx);hp.emit();lp.emit();
    for(auto &l:lfos)l.emit();
    if(writes!=7)std::exit(7);
    for(int i=0;i<writes;i++){put(wi[i]);put(ws[i]);}
    if(dynamic)for(float v:{hppot,lppot,fbpot,size})put(v);
  }
};
int main(){
  std::array<uint16_t,1024> sine;for(auto& v:sine)v=read<uint16_t>();
  std::array<float,1024> expo;for(auto& v:expo)v=read<float>();
  std::array<float,7> times;for(auto& v:times)v=read<float>();
  float size=read<float>(),fb=read<float>(),hp=read<float>(),lp=read<float>();
  uint32_t frames=read<uint32_t>(),dynamic=read<uint32_t>();Room room(size,fb,hp,lp,times);
  for(uint32_t n=0;n<frames;n++){
    float x=read<float>(),noise=read<float>();uint16_t update=read<uint16_t>();
    if(update){auto h=read<uint16_t>(),l=read<uint16_t>(),f=read<uint16_t>(),s=read<uint16_t>();
      if(h>1023||l>1023||f>1023||s>1023)std::exit(8);room.control(expo,h,l,f,s);}
    room.tick(sine,x,noise,dynamic!=0);
  }
  for(auto v:room.ring)put(v);
}
'''
def payload(sine,expo,times,profile,control):
    kind,size,fb,hp,lp,frames=profile
    data=bytearray(sine+expo+times+struct.pack("<4fII",size,fb,hp,lp,frames,bool(control)))
    for i in range(frames):
        x=input_sample(kind,i);noise=f(((i*53)%101-50)/64)
        data.extend(struct.pack("<ffH",x,noise,i in control))
        if i in control:data.extend(struct.pack("<4H",*control[i]))
    return bytes(data)

def measure(directory):
    d=pinned(directory)
    sine=initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0]
    expo=initializer(d["float_expo_table.c"].decode(),"float_expo_table","f")[0]
    elf=d["ROOM_2024.elf"];headers,_=load_payload(elf)
    h=headers[1]
    if h["virtual_address"]!=0x20000000 or h["file_bytes"]<28:raise ValueError("Original initialized delay values missing")
    times=elf[h["file_offset"]:h["file_offset"]+28]
    receipts=[json.loads((ROOT/f"database/source-revision-audits/super-room-arm-{name}-{cp}.json").read_text())for name,cp in (("signal",833),("dynamic",834))]
    rows=[]
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"room.cpp").write_text(CPP)
        subprocess.run(["c++","-std=c++20","-O2","-fno-fast-math","-ffp-contract=off","room.cpp","-o","room"],cwd=p,check=True,capture_output=True,timeout=90)
        for i,(profile,control)in enumerate([(p,{})for p in FIXED]+[(p,events(p[-1],i))for i,p in enumerate(DYNAMIC)]):
            inp=payload(sine,expo,times,profile,control)
            data=subprocess.check_output([p/"room"],input=inp,timeout=90)
            if data!=subprocess.check_output([p/"room"],input=inp,timeout=90):raise ValueError("C++ candidate replay differs")
            frame_bytes=176+16*bool(control)
            if len(data)!=profile[-1]*frame_bytes+30000:raise ValueError("Unexpected C++ trace length")
            trace=sha256(data[:-30000]).hexdigest();ring=sha256(data[-30000:]).hexdigest()
            target=receipts[0]["rows"][i]if i<len(FIXED)else receipts[1]["rows"][i-len(FIXED)]
            rows.append({"profile":profile,"dynamic_controls":bool(control),"frames":profile[-1],"frame_bytes":frame_bytes,
                         "cpp_trace_sha256":trace,"archived_trace_sha256":target["trace_sha256"],"trace_exact":trace==target["trace_sha256"],
                         "cpp_ring_sha256":ring,"archived_ring_sha256":target["ring_sha256"],"ring_exact":ring==target["ring_sha256"]})
    return {"scope":"ROOM_portable_Cpp20_candidate_vs_exact_archived_signal_and_dynamic_control_trace_hashes",
            "candidate_source_sha256":sha256(CPP.encode()).hexdigest(),"rows":rows,"frames":sum(r["frames"]for r in rows),
            "exact_trace_frames":sum(r["frames"]for r in rows if r["trace_exact"]),"all_rings_exact":all(r["ring_exact"]for r in rows),
            "actual_compiler":"c++ -std=c++20 -O2 -fno-fast-math -ffp-contract=off",
            "Vult_or_plugin_qualified":False,"actual_realtime_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
