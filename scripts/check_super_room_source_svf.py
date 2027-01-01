"""Original ROOM C SVF host and non-fused oracle versus archived recurrence."""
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
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_room_arm_svf import PROFILES,SIGNALS,STEPS,signal,init_coefficients,update
from scripts.check_super_chorus_signal_host import f

FILES=("c_filters.c","c_filters.h","lerp.c","lerp.h")
STUB="#include <stdint.h>\n#include <math.h>\n#define SAMPLE_RATE 32000.0f\n#define RAMFUNC\n"
HOST=r'''
#include <stdio.h>
#include "c_filters.h"
int main(void) {
    float frequency,q,x;
    int steps;
    while(scanf("%f %f %d",&frequency,&q,&steps)==3) {
        svf_typedef state={0};
        svf_init(&state,frequency,q);
        if(fwrite(&state,sizeof(float),8,stdout)!=8)return 3;
        for(int n=0;n<steps;n++) {
            if(scanf("%f",&x)!=1)return 2;
            svf_tick(&state,x);
            if(fwrite(&state,sizeof(float),8,stdout)!=8)return 3;
        }
    }
    return feof(stdin)?0:2;
}
'''
def host(d):
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)
        for n in FILES:(p/n).write_bytes(d[n])
        (p/"main.h").write_text(STUB)
        (p/"host.c").write_text(HOST)
        subprocess.run(["cc","-std=c11","-O2","-fno-fast-math","-ffp-contract=off","-ffunction-sections","-Wl,--gc-sections",
                        "c_filters.c","lerp.c","host.c","-lm","-o","host"],cwd=p,check=True,capture_output=True,timeout=60)
        payload="".join(f"{freq} {q} {STEPS}\n"+" ".join(str(signal(kind,i))for i in range(STEPS))+"\n"
                        for freq,q in PROFILES for kind in SIGNALS).encode()
        data=subprocess.check_output([p/"host"],input=payload,timeout=60)
        if data!=subprocess.check_output([p/"host"],input=payload,timeout=60):raise ValueError("Original host replay differs")
    if len(data)!=len(PROFILES)*len(SIGNALS)*(STEPS+1)*32:raise ValueError("Unexpected source host record length")
    return data

def measure(directory):
    d=pinned(directory)
    if b"32000.0f"not in d["main.h"]:raise ValueError("Source host sample-rate shim differs")
    data=host(d);rows=[];cursor=0
    for freq,q in PROFILES:
        for kind in SIGNALS:
            src=(0.,)*5+init_coefficients(freq,q,"source")
            archived=(0.,)*5+init_coefficients(freq,q,"archived")
            actual=struct.unpack_from("<8f",data,cursor);cursor+=32
            init_exact=struct.pack("<8f",*src)==struct.pack("<8f",*actual)
            count=0;arc=0;ah=sha256();eh=sha256();max_diff=0.
            for i in range(STEPS):
                x=signal(kind,i);src=update(x,src,"source");archived=update(x,archived,"archived")
                measured=struct.unpack_from("<8f",data,cursor);record=data[cursor:cursor+32];cursor+=32
                want=struct.pack("<8f",*src);ar=struct.pack("<8f",*archived)
                ah.update(record);eh.update(want);count+=record==want;arc+=record==ar
                max_diff=max(max_diff,max(abs(a-b)for a,b in zip(measured,archived)))
            rows.append({"frequency_argument":freq,"q_argument":q,"signal":kind,"frames":STEPS,"init_matches_nonfused":init_exact,
                         "source_exact_frames":count,"source_matches_archived_formula_frames":arc,
                         "source_trace_sha256":ah.hexdigest(),"nonfused_reference_trace_sha256":eh.hexdigest(),"max_archive_state_difference_counts":max_diff})
    return {"scope":"ROOM_unmodified_original_SVF_C_host_nonfused_reference_and_archived_formula",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in (*FILES,"main.h")},
            "host_compile":"cc -std=c11 -O2 -fno-fast-math -ffp-contract=off","rows":rows,
            "frames":sum(r["frames"]for r in rows),"source_exact_frames":sum(r["source_exact_frames"]for r in rows),
            "source_matches_archived_formula_frames":sum(r["source_matches_archived_formula_frames"]for r in rows),
            "init_exact_profiles":sum(r["init_matches_nonfused"]for r in rows),"source_host_trace_sha256":sha256(data).hexdigest(),
            "stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
