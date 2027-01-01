"""Independent novel stimuli and controls for the bounded archived DSP reference."""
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
from scripts.check_super_chorus_archive import exact
from scripts.check_super_chorus_arm_signal import evaluate
from scripts.check_super_chorus_archived_reference import reference
from scripts.check_super_chorus_signal_host import bits,f
FRAMES=30500
PROFILES=((137,700,127,333,100),(701,2555,800,200,900),(941,4095,1021,1020,1023),
          (17,0,1022,1023,64),(512,1900,0,1021,0),(123,1901,1023,1022,768))

def stimulus():
    x=[];seed=0x1d23a9
    for i in range(FRAMES):
        seed=(1664525*seed+1013904223)&0xffffffff
        if i<5000:v=(i%257-128)*12
        elif i<17000:v=((seed>>20)&4095)-2048
        elif i<24000:v=2047 if (i//73)%2 else -2048
        else:v=0
        tick=int(i==0 or (i*961+3199)//6401!=((i-1)*961+3199)//6401)
        x.append((v,tick))
    return x

def measure(directory):
    files=pinned(directory);e=exact(directory);elf=files["CHORUS_2024.elf"]
    if elf!=e["chorus_G431.elf"]:raise ValueError("Original duplicate ELF differs")
    x=stimulus();rows=[]
    for p in PROFILES:
        init,a,maxb=evaluate(elf,p,x);b=reference(files,p,x)
        counts=[0]*8;errs=[0.]*8;dac_matches=0;clamp_count=0
        for aa,bb in zip(a,b):
            for i,(v,w)in enumerate(zip(aa,bb)):
                eq=v==w if i in (1,2,6)else bits(v)==bits(w)
                counts[i]+=int(eq);errs[i]=max(errs[i],abs(v-w))
            # Source ISR's numeric conversion, not actual STM32 DAC register operation.
            da,db=int(f(aa[0]+2048)),int(f(bb[0]+2048))
            if not 1<=da<=4095:raise ValueError("Bounded output code escaped")
            dac_matches+=int(da==db)
            clamp_count+=int(abs(aa[0])==2047)
        trace=b"".join(struct.pack("<fHIfffhf",*r)for r in a)
        rows.append({"profile":p,"matches_by_probe":counts,"max_error_by_probe":errs,
                     "all_match":all(n==len(x)for n in counts),"ELF_trace_sha256":sha256(trace).hexdigest(),
                     "derived_DAC_code_matches":dac_matches,"archive_clamped_frames":clamp_count,
                     "max_blocks_observed":maxb,"ring_wraps":sum(r[1]==0 for r in a)})
    return {"scope":"CHORUS_archived_fused_operation_reference_independent_heldout_electrical_sequences",
            "ELF_sha256":sha256(elf).hexdigest(),"frames_per_profile":FRAMES,"rows":rows,
            "scalar_comparisons":len(rows)*FRAMES*8,"matches":sum(sum(r["matches_by_probe"])for r in rows),
            "derived_DAC_code_comparisons":len(rows)*FRAMES,"derived_DAC_code_matches":sum(r["derived_DAC_code_matches"]for r in rows),
            "fully_matching_profiles":sum(r["all_match"]for r in rows),"prior_source_ELF_refusals_retained":208621,
            "actual_DAC_register_or_analog_output_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
