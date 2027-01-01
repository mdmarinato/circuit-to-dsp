"""Unmodified original source host controls vs independent binary32 recurrence."""
import argparse
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,ASSETS
from scripts.check_super_chorus_elf_tables import initializer
FILES=("chorus.c","chorus.h","dynamic_smooth.c","dynamic_smooth.h","c_filters.c","c_filters.h","lerp.c","lerp.h","big_sine_wave.h","float_expo_table.c","float_expo_table.h")
HOST=r'''
#include <stdio.h>
#include "main.h"
#include "chorus.h"
int main(void) {
    chorus_init();
    unsigned int v;
    while (scanf("%u",&v)==1) {
        if (v>1023) return 2;
        lfo_rate_pot=0; lfo_amt_pot=0; feedback_pot=0;delay_pot=0;
        chorus_params_typedef p={0,1900,v,v,0};
        for (int i=0;i<1024;i++) chorus_control_tick(&p);
        printf("%u %.9g %.9g\n",v,lfo_rate_pot,lfo_amt_pot);
    }
    return feof(stdin)?0:2;
}
'''
STUB="#include <stdint.h>\n#define SAMPLE_RATE 53333\n"

def host(files):
    with tempfile.TemporaryDirectory()as tp:
        p=Path(tp)
        for name in FILES:(p/name).write_bytes(files[name])
        (p/"main.h").write_text(STUB);(p/"host.c").write_text(HOST)
        subprocess.run(["cc","-std=c11","-O2","-fcommon","-fno-fast-math","-ffp-contract=off",
                        *[n for n in FILES if n.endswith(".c")],"host.c","-lm","-o","host"],cwd=p,check=True,capture_output=True,timeout=90)
        payload="".join(f"{i}\n"for i in range(1024)).encode()
        actual=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if actual!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Source host repeat changed")
        bad=subprocess.run([p/"host"],input=b"1024\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid control index accepted")
    a=np.asarray([[float(v)for v in line.split()]for line in actual.decode().splitlines()],dtype=np.float64)
    if a.shape!=(1024,3)or not np.array_equal(a[:,0],np.arange(1024)) or not np.isfinite(a).all():raise ValueError("Incomplete original source host output")
    return actual,a[:,1:].astype("<f4")

def expected(files):
    raw,count=initializer(files["float_expo_table.c"].decode(),"float_expo_table","f",1024)
    values=np.frombuffer(raw,dtype="<f4")
    targets=values[:,None]*np.asarray([75.,14999.],dtype=np.float32)
    v=np.zeros_like(targets)
    for _ in range(1024):v=v+((targets-v)*np.float32(.03))
    return v

def measure(directory):
    f=pinned(directory)
    if b"#define SAMPLE_RATE"not in f["main.h"] or b"53333"not in f["main.h"] or b"#define CHORUS_BUFFER_LENGTH 15000"not in f["chorus.h"]:
        raise ValueError("Minimal HAL-free host boundary differs from original constants")
    irq=f["stm32g4xx_it.c"].decode()
    for stmt in ("params.lfo_rate = ADC1_channel_data[RATE_POT_INDEX] >> 2;", "params.lfo_amount = ADC1_channel_data[AMT_POT_INDEX] >> 2;"):
        if stmt not in irq:raise ValueError("Original ADC index mapping differs")
    raw,a=host(f);b=expected(f)
    same=np.all(a.view("<u4")==b.view("<u4"),axis=1)
    zeros=np.flatnonzero(np.all(a==0,axis=1)).tolist()
    drops=(np.flatnonzero(np.any(a[1:]<a[:-1],axis=1))+1).tolist()
    adc=[i for i in range(4096)if i>>2 in zeros]
    return {"scope":"CHORUS_unmodified_source_Host_rate_and_amount_control_binary32_replay",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in (*FILES,"main.h","stm32g4xx_it.c")},
            "host_stub_sha256":sha256(STUB.encode()).hexdigest(),"host_driver_sha256":sha256(HOST.encode()).hexdigest(),
            "source_host_trace_sha256":sha256(raw).hexdigest(),"control_updates_per_index":1024,
            "indices":1024,"exact_bitwise_pair_matches":int(np.count_nonzero(same)),
            "max_absolute_difference":float(np.max(abs(a-b))),"independent_reference_zero_indices":np.flatnonzero(np.all(b==0,axis=1)).tolist(),
            "zero_indices":zeros,"downward_transition_indices":drops,"12bit_shifted_ADC_codes_for_zero_indices":adc,
            "index_1020_rate_and_amount":a[1020].astype(float).tolist(),
            "firmware_executed_or_flashed":False,"physical_ADC_range_and_knob_tracking_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
