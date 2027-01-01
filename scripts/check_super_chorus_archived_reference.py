"""Independent operation-order model of archived ELF DSP, not current C-source substitution."""
import argparse
import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import exact,load_payload
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_signal_host import f,bits,PROFILES,FRAMES,stimulus
from scripts.check_super_chorus_arm_signal import evaluate

def reference(files,profile,x):
    sine=struct.unpack("<1024H",initializer(files["big_sine_wave.h"].decode(),"sine_10b","H",1024)[0])
    expo=struct.unpack("<1024f",initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    _,image=load_payload(files["CHORUS_2024.elf"])
    lit=lambda va:struct.unpack_from("<f",image,va-0x08000000)[0]
    gain=lambda hz:f(hz*lit(0x08001d8c))
    alpha=lit(0x080020ac);delay_alpha=lit(0x080020c4)
    mul_add=lambda a,b,c:f(a*b+c)
    smoothed=lambda old,target,k:mul_add(f(target-old),k,old)
    def filt(v,state,a,q):
        band,low=state
        low=mul_add(a,band,low)
        high=f(mul_add(-q,band,v)-low)
        band=mul_add(a,high,band)
        return (band,low),low,high
    hstate=(0.,0.);lstate=(0.,0.)
    ah,al=gain(150),gain(8000);qh,ql=f(1/f(1.5)),f(1/f(.707))
    gc=f(math.tan(f(f(.05)*lit(0x080022f8))));g0=f(f(2*gc)/f(1+gc))
    rate=amount=fb=delay=s1=s2=modulation=feedback=0.
    phase=idx=0;N=15000;buf=[0]*N
    ctrl_delay,ctrl_cv,ctrl_amount,ctrl_rate,ctrl_fb=profile
    params=(expo[ctrl_rate],expo[ctrl_amount],float(ctrl_fb),float(min(1023,max(0,ctrl_delay+(ctrl_cv-1900)*.75))))
    gain=(75.,14999.,1/1024,1/1024)
    out=[]
    for sample,tick in x:
        if tick:
            rate=mul_add(mul_add(params[0],gain[0],-rate),alpha,rate)
            amount=mul_add(mul_add(params[1],gain[1],-amount),alpha,amount)
            fb=mul_add(mul_add(params[2],gain[2],-fb),alpha,fb)
            delay=mul_add(mul_add(params[3],gain[3],-delay),delay_alpha,delay)
        hstate,_,high=filt(float(sample),hstate,ah,qh)
        lstate,low,_=filt(high,lstate,al,ql)
        stored=f(f(low*lit(0x08001f70))+feedback)
        idx=(idx+1)%N
        if not -32768<=stored<32768:raise ValueError("Bounded stored counts differ")
        buf[idx]=int(stored)
        phase=(phase+int(f(lit(0x08001f78)*rate)))&0xffffffff
        amp=f(mul_add(sine[phase>>22]-512,lit(0x08001f80),.5)*amount)
        modulation=smoothed(modulation,amp,alpha)
        g=min(1.,mul_add(2.,abs(f(s2-s1)),g0))
        s1=smoothed(s1,delay,g);s2=smoothed(s2,s1,g)
        pos=mul_add(-s2,lit(0x08001fa8),mul_add(f(s2-1.),modulation,float(idx)))
        if pos<0:pos=f(pos+N)
        if pos>N-1:pos=f(pos-N)
        i=int(pos);frac=f(pos-i)
        if not 0<=i<N:raise ValueError("Unsupported archived buffer address")
        reading=mul_add(buf[(i+1)%N]-buf[i],frac,buf[i])
        reading=max(-2047.,min(2047.,reading))
        feedback=f(reading*(-fb))
        out.append((reading,idx,phase,modulation,s2,feedback,buf[idx],stored))
    return out

def measure(directory):
    files=pinned(directory);e=exact(directory);elf=files["CHORUS_2024.elf"]
    if elf!=e["chorus_G431.elf"]:raise ValueError("Original duplicate ELF differs")
    x=stimulus();rows=[]
    for p in PROFILES:
        init,a,maxb=evaluate(elf,p,x);b=reference(files,p,x)
        exact_counts=[0]*8;max_errors=[0.]*8
        for aa,bb in zip(a,b):
            for i,(v,w)in enumerate(zip(aa,bb)):
                eq=v==w if i in (1,2,6)else bits(v)==bits(w)
                exact_counts[i]+=int(eq);max_errors[i]=max(max_errors[i],abs(v-w))
        rows.append({"profile":p,"matches_by_probe":exact_counts,"max_error_by_probe":max_errors,
                     "all_match":all(n==len(x)for n in exact_counts)})
    return {"scope":"CHORUS_archived_ELF_operation_order_independent_fused_reference",
            "ELF_sha256":sha256(elf).hexdigest(),"frames_per_profile":FRAMES,"rows":rows,
            "scalar_comparisons":len(rows)*FRAMES*8,"matches":sum(sum(r["matches_by_probe"])for r in rows),
            "fully_matching_profiles":sum(r["all_match"]for r in rows),
            "prior_source_ELF_refusals_retained":208621,"prior_mathematical_cyclic_refusals_retained":10,
            "actual_peripherals_and_hardware_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
