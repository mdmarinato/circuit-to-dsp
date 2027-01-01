"""Portable JS candidate compared to actual archived ROOM trace hashes."""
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
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_room_portable_cpp import payload,FIXED,DYNAMIC,events

JS=r'''
const fs=require("node:fs");
const input=fs.readFileSync(0);let pos=0;
const u16=()=>{const v=input.readUInt16LE(pos);pos+=2;return v;};
const u32=()=>{const v=input.readUInt32LE(pos);pos+=4;return v;};
const f32=()=>{const v=input.readFloatLE(pos);pos+=4;return v;};
const f=Math.fround;
const sine=Array.from({length:1024},u16),expo=Array.from({length:1024},f32);
const times=Array.from({length:7},f32);
let size=f32(),fbpot=f32(),hpA=f32(),lpA=f32();
const frames=u32(),dynamic=u32(),N=15000;
const result=Buffer.alloc(frames*(176+(dynamic?16:0))+30000);let at=0;
function putU16(v){ result.writeUInt16LE(v&65535,at);at+=2; }
function putU32(v){ result.writeUInt32LE(v>>>0,at);at+=4; }
function putF(v){ result.writeFloatLE(v,at);at+=4; }
const ring=new Int16Array(N);
const lfos=Array.from({length:4},()=>({raw:0,out:0,inc:0,phase:0}));
const freq=[2.2,1.1,5.4,4.1].map(f);
function lfoTick(lfo,i){
  lfo.inc=Math.trunc(f(f(80531.140625)*freq[i]));
  lfo.phase=(lfo.phase+lfo.inc)>>>0;
  lfo.raw=sine[((lfo.phase>>>22)+1)&1023];lfo.out=f((lfo.raw-512)/512);
}
function filter(freq,a){return {low:0,high:0,band:0,d1:0,d2:0,freq:f(freq),a,q:f(1/f(.8))};}
const hp=filter(250,hpA),lp=filter(2500,lpA);
function filterTick(s,x){s.low=f(s.a*s.d1+s.d2);s.high=f(f(x-s.d1*s.q)-s.low);s.band=f(s.a*s.high+s.d1);s.d1=s.band;s.d2=s.low;}
function filterEmit(s){for(const key of ["low","high","band","d1","d2","freq","a","q"])putF(s[key]);}
let feedback=0,maximum=0,smooth=0,hppot=0,lppot=0,wr=0,idx=0,writes=[];
function allpass(delay,x,mod){
  const step=f(delay*32),frac=f(step*mod);
  if(frac<0||frac>N)throw Error("delay");
  const ip=Math.trunc(frac),j=(wr+ip)%N,k=Math.trunc(f(wr+step))%N;
  const z=f((ring[(j+1)%N]-ring[j])*f(frac-ip)+ring[j]);
  const store=f(x-z*.5),out=f(store*.5+z);
  if(!Number.isFinite(store)||store<=-32769||store>=32768)throw Error("store");
  ring[wr]=Math.trunc(store);writes.push([wr,ring[wr]]);wr=k;return out;
}
function control(h,l,fb,s){
  if(Math.max(h,l,fb,s)>1023)throw Error("raw domain");
  hppot=f(f(expo[h]-hppot)*f(.03)+hppot);
  lppot=Math.min(f(.9999),f(f(expo[l]*f(1.05)-lppot)*f(.03)+lppot));
  fbpot=f(f(fb*f(-1/1024)-fbpot)*f(.03)+fbpot);
  size=f(f(expo[Math.trunc(f(s*f(.9)))+102]-size)*f(.001)+size);
  hp.a=f(hppot*f(.7));lp.a=lppot;
}
for(let n=0;n<frames;n++){
  let x=f32(),noise=f32();if(u16())control(u16(),u16(),u16(),u16());
  for(let i=0;i<4;i++)lfoTick(lfos[i],i);
  smooth=f(f(noise-smooth)*f(.01)+smooth);
  const amt=f(size*f(.005));wr=idx;idx=(idx+N-1)%N;writes=[];
  for(let i=0;i<4;i++)x=allpass(times[i],x,size);
  x=allpass(times[4],f(x+feedback),f(size-lfos[0].out*amt));
  x=allpass(times[5],x,size);x=allpass(times[6],x,f(size-lfos[1].out*amt));
  filterTick(hp,x);filterTick(lp,hp.high);feedback=f(lp.low*fbpot);
  const out=lp.low<-2047?-2047:lp.low>2047?2047:lp.low;maximum=maximum<out?out:maximum;
  for(const v of [out,feedback,maximum,smooth])putF(v);putU16(wr);putU16(idx);
  filterEmit(hp);filterEmit(lp);
  for(const l of lfos){putU16(l.raw);putU16(0);putF(l.out);putU32(l.inc);putU32(l.phase);}
  if(writes.length!==7)throw Error("write count");
  for(const w of writes){putU16(w[0]);putU16(w[1]);}
  if(dynamic)for(const v of [hppot,lppot,fbpot,size])putF(v);
}
for(const v of ring)putU16(v);
if(at!==result.length||pos!==input.length)throw Error("length");
process.stdout.write(result);
'''
def measure(directory):
    d=pinned(directory)
    sine=initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0]
    expo=initializer(d["float_expo_table.c"].decode(),"float_expo_table","f")[0]
    elf=d["ROOM_2024.elf"];headers,_=load_payload(elf);h=headers[1]
    if h["virtual_address"]!=0x20000000 or h["file_bytes"]<28:raise ValueError("Original initialized delay values missing")
    times=elf[h["file_offset"]:h["file_offset"]+28]
    receipts=[json.loads((ROOT/f"database/source-revision-audits/super-room-arm-{name}-{cp}.json").read_text())for name,cp in (("signal",833),("dynamic",834))]
    rows=[]
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"room.cjs").write_text(JS)
        for i,(profile,control)in enumerate([(p,{})for p in FIXED]+[(p,events(p[-1],i))for i,p in enumerate(DYNAMIC)]):
            inp=payload(sine,expo,times,profile,control);data=subprocess.check_output(["node",p/"room.cjs"],input=inp,timeout=90)
            if data!=subprocess.check_output(["node",p/"room.cjs"],input=inp,timeout=90):raise ValueError("JS candidate replay differs")
            frame_bytes=176+16*bool(control)
            if len(data)!=profile[-1]*frame_bytes+30000:raise ValueError("Unexpected JS trace length")
            trace=sha256(data[:-30000]).hexdigest();ring=sha256(data[-30000:]).hexdigest()
            target=receipts[0]["rows"][i]if i<len(FIXED)else receipts[1]["rows"][i-len(FIXED)]
            rows.append({"profile":profile,"dynamic_controls":bool(control),"frames":profile[-1],"frame_bytes":frame_bytes,
                         "js_trace_sha256":trace,"archived_trace_sha256":target["trace_sha256"],"trace_exact":trace==target["trace_sha256"],
                         "js_ring_sha256":ring,"archived_ring_sha256":target["ring_sha256"],"ring_exact":ring==target["ring_sha256"]})
    return {"scope":"ROOM_portable_JS_candidate_vs_exact_archived_signal_and_dynamic_trace_hashes",
            "candidate_source_sha256":sha256(JS.encode()).hexdigest(),"rows":rows,"frames":sum(r["frames"]for r in rows),
            "exact_trace_frames":sum(r["frames"]for r in rows if r["trace_exact"]),"all_rings_exact":all(r["ring_exact"]for r in rows),
            "actual_host":"Node.js explicit Math.fround","Vult_or_plugin_qualified":False,"actual_realtime_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
