"""Portable JavaScript binary32 archived-operation candidate measured against actual ARM ELF."""
import argparse
import json
import math
import struct
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_arm_signal import evaluate
from scripts.check_super_chorus_archived_holdout import stimulus,PROFILES,FRAMES
from scripts.check_super_chorus_signal_host import bits,f

CODE=r'''
const fs=require('fs'), F=Math.fround, A=(a,b,c)=>F(a*b+c);
const N=15000, sine=Uint16Array.from(SINE_LITERALS),expo=Float32Array.from(EXPO_LITERALS);
const alpha=ALPHA,delay_alpha=DELAY_ALPHA,hp_a=HP_A,lp_a=LP_A,g0=G0,phase_gain=PHASE_GAIN;
class Filter {
  constructor(){this.band=0;this.low=0;}
  update(x,a,q,highOut){
    this.low=A(a,this.band,this.low);
    const high=F(A(-q,this.band,x)-this.low);
    this.band=A(a,high,this.band);
    return highOut?high:this.low;
  }
}
class Model {
  constructor(){
    this.hp=new Filter();this.lp=new Filter();this.ring=new Int16Array(N);
    this.rate=this.amount=this.fb=this.delay=this.l1=this.l2=this.mod=this.feedback=this.stored=this.index=this.phase=0;
  }
  control(d,cv,m,r,g){
    if(![d,cv,m,r,g].every(Number.isInteger)||d<0||d>1023||cv<0||cv>4095||m<0||m>1023||r<0||r>1023||g<0||g>1023)throw Error('control range');
    this.rate=A(A(expo[r],75,-this.rate),alpha,this.rate);
    this.amount=A(A(expo[m],14999,-this.amount),alpha,this.amount);
    this.fb=A(A(g,1/1024,-this.fb),alpha,this.fb);
    const target=Math.max(0,Math.min(1023,A(cv-1900,.75,d)));
    this.delay=A(A(target,1/1024,-this.delay),delay_alpha,this.delay);
  }
  tick(sample){
    if(!Number.isInteger(sample)||sample<-2048||sample>2047)throw Error('input range');
    const h=this.hp.update(sample,hp_a,F(1/F(1.5)),true);
    const l=this.lp.update(h,lp_a,F(1/F(.707)),false);
    this.stored=F(F(l*F(.7))+this.feedback);
    if(!Number.isFinite(this.stored)||this.stored<-32768||this.stored>=32768)throw Error('storage range');
    this.index=(this.index+1)%N;this.ring[this.index]=Math.trunc(this.stored);
    this.phase=(this.phase+Math.trunc(F(this.rate*phase_gain)))>>>0;
    const amp=F(A(sine[this.phase>>>22]-512,1/1024,.5)*this.amount);
    this.mod=A(F(amp-this.mod),alpha,this.mod);
    const g=Math.min(1,A(2,Math.abs(F(this.l2-this.l1)),g0));
    this.l1=A(F(this.delay-this.l1),g,this.l1);this.l2=A(F(this.l1-this.l2),g,this.l2);
    let pos=A(-this.l2,14999,A(F(this.l2-1),this.mod,this.index));
    if(pos<0)pos=F(pos+N);
    if(pos>N-1)pos=F(pos-N);
    if(pos<=-1||pos>=N)throw Error('position range');
    const i=Math.trunc(pos);
    const out=Math.max(-2047,Math.min(2047,A(this.ring[(i+1)%N]-this.ring[i],F(pos-i),this.ring[i])));
    this.feedback=F(out*(-this.fb));
    if(!Number.isFinite(out))throw Error('output nonfinite');
    return out;
  }
}
const req=JSON.parse(fs.readFileSync(0,'utf8')),model=new Model();
if(!Array.isArray(req.profile)||req.profile.length!==5||!Array.isArray(req.x))throw Error('shape');
const raw=Buffer.alloc(req.x.length*28);let o=0;
for(const [sample,ctl] of req.x){
  if(ctl!==0&&ctl!==1)throw Error('control flag');
  if(ctl)model.control(...req.profile);
  const y=model.tick(sample);
  raw.writeFloatLE(y,o);o+=4;raw.writeUInt16LE(model.index,o);o+=2;
  raw.writeUInt32LE(model.phase,o);o+=4;raw.writeFloatLE(model.mod,o);o+=4;
  raw.writeFloatLE(model.l2,o);o+=4;raw.writeFloatLE(model.feedback,o);o+=4;
  raw.writeInt16LE(model.ring[model.index],o);o+=2;raw.writeFloatLE(model.stored,o);o+=4;
}
process.stdout.write(raw);
'''
def source(files):
    _,image=load_payload(files["CHORUS_2024.elf"])
    lit=lambda va:struct.unpack_from("<f",image,va-0x08000000)[0]
    sine=struct.unpack("<1024H",initializer(files["big_sine_wave.h"].decode(),"sine_10b","H",1024)[0])
    expo=struct.unpack("<1024f",initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    gc=f(math.tan(f(f(.05)*lit(0x080022f8))))
    values={"SINE_LITERALS":json.dumps(sine,separators=(",",":")),"EXPO_LITERALS":json.dumps(expo,separators=(",",":")),
            "ALPHA":repr(lit(0x080020ac)),"DELAY_ALPHA":repr(lit(0x080020c4)),
            "HP_A":repr(f(150*lit(0x08001d8c))),"LP_A":repr(f(8000*lit(0x08001d8c))),
            "G0":repr(f(f(2*gc)/f(1+gc))),"PHASE_GAIN":repr(lit(0x08001f78))}
    s=CODE
    for k in sorted(values,key=len,reverse=True):s=s.replace(k,values[k])
    return s

def measure(directory):
    files=pinned(directory);src=source(files);elf=files["CHORUS_2024.elf"];x=stimulus();rows=[]
    for profile in PROFILES:
        payload=json.dumps({"profile":profile,"x":x},separators=(",",":")).encode()
        actual=subprocess.check_output(["node","-e",src],input=payload,timeout=60)
        if actual!=subprocess.check_output(["node","-e",src],input=payload,timeout=60):raise ValueError("JS repeat differs")
        _,archived,_=evaluate(elf,profile,x)
        expected=b"".join(struct.pack("<fHIfffhf",*r)for r in archived)
        if len(actual)!=len(expected):raise ValueError("Incomplete JS trace")
        counts=[0]*8;errs=[0.]*8
        for aa,bb in zip(struct.iter_unpack("<fHIfffhf",actual),struct.iter_unpack("<fHIfffhf",expected)):
            for i,(v,w)in enumerate(zip(aa,bb)):
                counts[i]+=int(v==w if i in (1,2,6)else bits(v)==bits(w))
                errs[i]=max(errs[i],abs(v-w))
        rows.append({"profile":profile,"matches_by_probe":counts,"max_error_by_probe":errs,
                     "byte_identical_trace":actual==expected,"portable_trace_sha256":sha256(actual).hexdigest(),
                     "ELF_trace_sha256":sha256(expected).hexdigest()})
    bad=subprocess.run(["node","-e",src],input=b'{"profile":[0,1900,0,0,0],"x":[[4096,1]]}',capture_output=True,timeout=30)
    if bad.returncode==0 or bad.stdout:raise ValueError("Out-of-range input accepted")
    return {"scope":"CHORUS_archived_operation_portable_JavaScript_candidate_vs_actual_CPU_emulation",
            "ELF_sha256":sha256(elf).hexdigest(),"generated_source_sha256":sha256(src.encode()).hexdigest(),
            "frames_per_profile":FRAMES,"rows":rows,"scalar_comparisons":len(rows)*FRAMES*8,
            "matches":sum(sum(r["matches_by_probe"])for r in rows),"byte_identical_profiles":sum(r["byte_identical_trace"]for r in rows),
            "prior_source_ELF_refusals_retained":208621,"outside_input_refused":True,
            "browser_callback_or_realtime_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
