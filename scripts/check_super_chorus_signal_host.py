"""Unmodified source host and independent source-operation replay; not a target MCU."""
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
from scripts.check_super_chorus_intake import pinned,ASSETS
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_controls import FILES,STUB

N=15000
FRAMES=16200
PROFILES=((0,1900,0,0,0),(500,1900,512,512,500),(1023,1900,1020,1020,0),(512,1900,1023,1023,768))
HOST=r'''
#include <stdio.h>
#include <stdint.h>
#include "main.h"
#include "chorus.h"
int main(void) {
    chorus_init();
    unsigned delay,cv,amount,rate,fb;
    int signal,new_control;
    if (scanf("%u %u %u %u %u",&delay,&cv,&amount,&rate,&fb)!=5) return 2;
    if (delay>1023 || cv>4095 || amount>1023 || rate>1023 || fb>1023) return 2;
    chorus_params_typedef p={delay,cv,amount,rate,fb};
    while (scanf("%d %d",&signal,&new_control)==2) {
        if (signal<-2048 || signal>2047 || (new_control!=0 && new_control!=1)) return 2;
        if (new_control) chorus_control_tick(&p);
        float o=chorus_tick((float)signal);
        printf("%.9g %u %u %.9g %.9g %.9g %d %.9g\n",o,chorus_buffer_index_in,
               chorus_lfo.phase_index,buffer_modulation,delay_pot_filter,feedback,
               chorus_buffer[chorus_buffer_index_in],buffer_signal_input);
    }
    return feof(stdin)?0:2;
}
'''

def f(x):return struct.unpack("<f",struct.pack("<f",x))[0]
def bits(x):return struct.pack("<f",x)
def smoothed(old,target,k):return f(old+f(f(target-old)*k))

def stimulus():
    return [( ((i*137+17)%1001)-500 if i<12000 else 0, int(i==0 or i*961//6401!=(i-1)*961//6401))for i in range(FRAMES)]

def host(files,profile,x):
    with tempfile.TemporaryDirectory()as td:
        p=Path(td)
        for n in FILES:(p/n).write_bytes(files[n])
        (p/"main.h").write_text(STUB);(p/"host.c").write_text(HOST)
        subprocess.run(["cc","-std=c11","-O2","-fcommon","-fno-fast-math","-ffp-contract=off",
                        *[n for n in FILES if n.endswith(".c")],"host.c","-lm","-o","host"],cwd=p,check=True,capture_output=True,timeout=90)
        payload=(" ".join(map(str,profile))+"\n"+"".join(f"{v} {tick}\n"for v,tick in x)).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=60)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=60):raise ValueError("Original source repeat changed")
    lines=[line.split()for line in raw.decode().splitlines()]
    if len(lines)!=len(x)or any(len(r)!=8 for r in lines):raise ValueError("Incomplete host observations")
    return raw,[(f(float(r[0])),int(r[1]),int(r[2]),f(float(r[3])),f(float(r[4])),f(float(r[5])),int(r[6]),f(float(r[7])))for r in lines]

def reference(files,profile,x):
    sine=struct.unpack("<1024H",initializer(files["big_sine_wave.h"].decode(),"sine_10b","H",1024)[0])
    expo=struct.unpack("<1024f",initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    # All coefficients interpreted at their authored binary32 operations.
    gain=lambda hz:f(f(f(6.28)*hz)/53333)
    def subfilter(v,state,a,q):
        band,low=state
        low=f(low+f(a*band))
        high=f(f(v-low)-f(q*band))
        band=f(f(a*high)+band)
        return (band,low),low,high
    hstate=(0.,0.);lstate=(0.,0.)
    ah,al=gain(150),gain(8000);qh,ql=f(1/f(1.5)),f(1/f(.707))
    wc=f(f(.05)/f(53000));gc=f(math.tan(f(f(3.14)*wc)));g0=f(f(2*gc)/f(1+gc))
    rate=amount=fb=delay=s1=s2=modulation=feedback=0.
    phase=idx=0;buf=[0]*N
    ctrl_delay,ctrl_cv,ctrl_amount,ctrl_rate,ctrl_fb=profile
    targets=(f(expo[ctrl_rate]*75),f(expo[ctrl_amount]*(N-1)),f(ctrl_fb/1024),
             f(min(1023,max(0,f(ctrl_delay+f((ctrl_cv-1900)*f(.75)))))/1024))
    out=[]
    for sample,tick in x:
        if tick:
            rate=smoothed(rate,targets[0],f(.03));amount=smoothed(amount,targets[1],f(.03))
            fb=smoothed(fb,targets[2],f(.03));delay=smoothed(delay,targets[3],f(.5))
        hstate,_,high=subfilter(float(sample),hstate,ah,qh)
        lstate,low,_=subfilter(high,lstate,al,ql)
        stored=f(f(low*f(.7))+feedback)
        idx=(idx+1)%N
        if not -32768<=stored<32768:raise ValueError("Host stored-count domain unsupported")
        buf[idx]=int(stored)
        phase=(phase+int(f(f(42949.6710)*rate)))&0xffffffff
        amp=f(f(f(f((sine[phase>>22]-512)*f(.001953125))*f(.5))+f(.5))*amount)
        modulation=smoothed(modulation,amp,f(.03))
        g=min(1.,f(g0+f(2.*abs(f(s2-s1)))))
        s1=smoothed(s1,delay,g);s2=smoothed(s2,s1,g)
        pos=f(f(idx-f(modulation*f(1.-s2)))-f(s2*(N-1)))
        # Preserve original source wrap condition, including previous wrap refusal.
        if pos<0:pos=f(pos+N)
        if pos>N-1:pos=f(pos-N)
        i=int(pos);frac=f(pos-i)
        if not 0<=i<N:raise ValueError("Source position outside supported buffer")
        reading=f(f((buf[(i+1)%N]-buf[i])*frac)+buf[i])
        reading=max(-2047.,min(2047.,reading))
        feedback=f(reading*f(-fb))
        out.append((reading,idx,phase,modulation,s2,feedback,buf[idx],stored))
    return out

def measure(directory):
    files=pinned(directory)
    x=stimulus();rows=[]
    for p in PROFILES:
        raw,a=host(files,p,x);b=reference(files,p,x)
        counts=[0]*8;maxerr=[0.]*8
        for aa,bb in zip(a,b):
            for i,(u,v)in enumerate(zip(aa,bb)):
                eq=u==v if i in (1,2,6)else bits(u)==bits(v)
                counts[i]+=int(eq);maxerr[i]=max(maxerr[i],abs(u-v))
        rows.append({"profile":p,"frames":len(x),"host_trace_sha256":sha256(raw).hexdigest(),"exact_matches_by_probe":counts,
                     "max_error_by_probe":maxerr,"exact_match_all":all(n==len(x)for n in counts),
                     "host_index_wraps":sum(row[1]==0 for row in a),"host_phase_changed":len({row[2]for row in a})>1})
    return {"scope":"CHORUS_unmodified_source_host_independent_binary32_source_operation_replay",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in (*FILES,"main.h")},
            "frames_per_profile":FRAMES,"probe_names":["output","buffer_index","phase","modulation","delay_smoothed","feedback","stored_integer","stored_fractional"],
            "rows":rows,"matching_profiles":sum(r["exact_match_all"]for r in rows),
            "scalar_comparisons":len(rows)*FRAMES*8,"synthetic_control_schedule_ratio":"961/6401",
            "prior_cyclic_interpolation_refusals_retained":10,"actual_MCU_irq_and_pin_mapping_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
