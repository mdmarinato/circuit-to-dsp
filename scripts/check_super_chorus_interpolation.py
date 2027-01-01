"""Replay unmodified original interpolation at actual buffer length vs cyclic oracle."""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,ASSETS
LENGTH=15000
HOST=r'''
#include <stdio.h>
#include "lerp.h"
int main(void) {
    int16_t buf[15000];
    for (int i=0;i<15000;i++) buf[i]=(int16_t)(((i*257+79)%4095)-2047);
    float p;
    while (scanf("%f",&p)==1) {
        if (!(p>=-15000.0f && p<15000.0f)) return 2;
        printf("%.9g\n",lerp_int16(buf,15000,p));
    }
    return feof(stdin)?0:2;
}
'''
def positions():
    p=[i+f for i in range(-LENGTH,LENGTH,59)for f in (0,.25,.5,.75)]
    p.extend(i+f for i in (-LENGTH,-LENGTH+1,-2,-1,0,1,LENGTH-2,LENGTH-1) for f in (0,.125,.25,.5,.75,.875))
    return sorted(set(p))

def oracle(p):
    b=lambda i:(i*257+79)%4095-2047
    y=p%LENGTH;i=math.floor(y)
    return b(i)+(b((i+1)%LENGTH)-b(i))*(y-i)

def host(files,p,mutant=False):
    with tempfile.TemporaryDirectory()as td:
        root=Path(td)
        original=files["lerp.c"]
        if mutant:
            original=original.replace(b"position > (_bufsize - 1)",b"position >= _bufsize",1)
            if original==files["lerp.c"]:raise ValueError("Expected exact hypothetical wrap condition absent")
        (root/"lerp.c").write_bytes(original)
        (root/"lerp.h").write_bytes(files["lerp.h"])
        (root/"main.h").write_text("#include <stdint.h>\n")
        (root/"host.c").write_text(HOST)
        subprocess.run(["cc","-std=c11","-O2","-fno-fast-math","-ffp-contract=off","lerp.c","host.c","-o","host"],cwd=root,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v}\n"for v in p).encode()
        raw=subprocess.check_output([root/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([root/"host"],input=payload,timeout=30):raise ValueError("Source host repeat differs")
        bad=subprocess.run([root/"host"],input=b"15000\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid host position accepted")
    a=[float(x)for x in raw.splitlines()]
    if len(a)!=len(p)or not all(math.isfinite(v)for v in a):raise ValueError("Incomplete source host output")
    return raw,a

def measure(directory):
    f=pinned(directory)
    if b"#define CHORUS_BUFFER_LENGTH 15000"not in f["chorus.h"]:raise ValueError("Original buffer length differs")
    p=positions();raw,a=host(f,p)
    corrected_raw,c=host(f,p,True)
    rows=[{"position":q,"source_actual":v,"cyclic_expected":oracle(q),"hypothetical_condition_actual":h,
           "source_error":abs(v-oracle(q)),"hypothetical_error":abs(h-oracle(q))}for q,v,h in zip(p,a,c)]
    bad=[r for r in rows if r["source_error"]!=0]
    return {"scope":"CHORUS_unmodified_source_15000_sample_buffer_cyclic_interpolation_and_separate_hypothetical_condition",
            "source_sha256":{k:ASSETS[k]["sha256"]for k in ("lerp.c","lerp.h","chorus.h")},
            "rows":rows,"source_matches":len(rows)-len(bad),"source_refusals":len(bad),
            "source_worst_sample_count_error":max(r["source_error"]for r in rows),
            "all_source_refusals_last_to_first_interval":all(r["position"]%LENGTH>LENGTH-1 for r in bad),
            "hypothetical_matches":sum(r["hypothetical_error"]==0 for r in rows),
            "original_trace_sha256":sha256(raw).hexdigest(),"hypothetical_trace_sha256":sha256(corrected_raw).hexdigest(),
            "hypothetical_condition_not_original_firmware":True,"firmware_executed_or_flashed":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
