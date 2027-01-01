"""Unmodified ROOM source allpass versus independent non-fused oracle and archived CPU."""
import argparse
import itertools
import json
import struct
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_room_arm_allpass import evaluate,buf,N,WRITES,DELAYS,INPUTS,MODS,FEEDBACK
from scripts.check_super_chorus_signal_host import f,bits

FILES=("shared_delays.c","shared_delays.h","delay.h")
STUB="#include <stdint.h>\n#define SAMPLE_RATE 32000.0f\n#define RAMFUNC\n"
HOST=r'''
#include <stdio.h>
#include <stdint.h>
#include "shared_delays.h"
int main(void){
  int write;float delay,sample,mod;
  static int16_t ring[15000];
  while(scanf("%d %f %f %f",&write,&delay,&sample,&mod)==4){
    if(write<0||write>=15000||mod<0) return 2;
    for(int i=0;i<15000;i++) ring[i]=(int16_t)((i*193+83)%4095-2047);
    shared_delay_t d={0};shared_delay_init(&d,ring,15000);d.write=(int16_t)write;d.index=(int16_t)write;
    const float out=shared_modulated_allpass(&d,delay,sample,.5f,mod);
    printf("%.9g %d %d\n",out,d.write,ring[write]);
  }
  return feof(stdin)?0:2;
}
'''
def reference(write,delay,signal,mod):
    step=f(f(delay)*32);frac=f(step*f(mod))
    if frac>N:return (0.,write,buf(write))
    j=(write+int(frac))%N;k=int(f(write+step))%N
    part=f(frac-int(frac));delayed=f(buf(j)+f((buf((j+1)%N)-buf(j))*part))
    v=f(f(signal)-f(delayed*FEEDBACK));out=f(f(v*FEEDBACK)+delayed)
    return out,k,int(v)

def host(files,cases):
    with tempfile.TemporaryDirectory()as root:
        p=Path(root)
        for n in FILES:(p/n).write_bytes(files[n])
        (p/"main.h").write_text(STUB);(p/"host.c").write_text(HOST)
        subprocess.run(["cc","-O2","-std=c11","-fno-fast-math","-ffp-contract=off","shared_delays.c","host.c","-o","host"],
                      cwd=p,check=True,capture_output=True,timeout=60)
        payload="".join(" ".join(map(str,row))+"\n"for row in cases).encode()
        out=subprocess.check_output([p/"host"],input=payload,timeout=60)
        if out!=subprocess.check_output([p/"host"],input=payload,timeout=60):raise ValueError("ROOM source host repeat differs")
    rows=[line.split()for line in out.decode().splitlines()]
    if len(rows)!=len(cases):raise ValueError("Source host incomplete")
    return out,[(f(float(v[0])),int(v[1]),int(v[2]))for v in rows]

def measure(directory):
    files=pinned(directory);cases=list(itertools.product(WRITES,DELAYS,INPUTS,MODS))
    cases += [(14999,164.,700.,3.),(0,500.,0.,1.),(14999,500.,-500.,1.)]
    if b"#define SAMPLE_RATE"not in files["main.h"] or b"32000.0f"not in files["main.h"]:raise ValueError("Source host stub differs")
    raw,a=host(files,cases);b=evaluate(files["ROOM_2024.elf"],cases);rows=[]
    for c,s,m in zip(cases,a,b):
        w=reference(*c);arch=(m["actual_output"],m["actual_next_write"],m["actual_stored"])
        rows.append({"case":c,"source":s,"source_expected":w,"ELF":arch,
                     "source_matches_reference":bits(s[0])==bits(w[0]) and s[1:]==w[1:],
                     "source_matches_ELF":bits(s[0])==bits(arch[0]) and s[1:]==arch[1:],
                     "output_difference_counts":abs(s[0]-arch[0]),"write_or_store_difference":s[1:]!=arch[1:]})
    return {"scope":"ROOM_unmodified_source_modulated_allpass_vs_nonfused_oracle_and_archived_CPU",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in (*FILES,"main.h")},
            "source_host_trace_sha256":sha256(raw).hexdigest(),"rows":rows,"cases":len(rows),
            "source_reference_matches":sum(r["source_matches_reference"]for r in rows),
            "source_ELF_matches":sum(r["source_matches_ELF"]for r in rows),
            "source_ELF_max_output_difference":max(r["output_difference_counts"]for r in rows),
            "source_ELF_write_or_store_differences":sum(r["write_or_store_difference"]for r in rows),
            "negative_fraction_source_cast_not_executed":True,"prior_archived_guard_refusals_retained":4,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
