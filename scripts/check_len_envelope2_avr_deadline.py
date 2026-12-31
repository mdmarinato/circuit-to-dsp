"""Attribute the actual reconstructed-AVR holdout callback deadline refusal."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_avr_active import ELF_SHA, LIB_SHA, SIM_REV

HOLDOUT=ROOT/"database/source-revision-audits/len-envelope2-avr-holdout-503.json"
BASE_TRACE="9b98c58324286a86cf7321cc2e8d082488e7b4eced0bf8fdadcb27732bc5e334"


def parse(raw):
    rows=[r.split(",") for r in raw.decode().splitlines()]
    pending=[int(r[1]) for r in rows if r[0]=="pending" and r[2]=="1"]
    starts=[int(r[1]) for r in rows if r[0]=="running" and r[2]=="1"]
    ends=[int(r[1]) for r in rows if r[0]=="running" and r[2]=="0"]
    gates=[(int(r[1]),int(r[2]),int(r[3])) for r in rows if r[0]=="gate_isr"]
    if (not starts or len(starts)!=len(ends) or len(gates)%2
            or any(b<=a for a,b in zip(starts,ends))):
        raise ValueError("Incomplete ISR events")
    early=[x for x in pending if x<starts[0]]
    pending=[x for x in pending if x>=starts[0]]
    if len(pending)!=len(starts) or any(p>s for p,s in zip(pending,starts)):
        raise ValueError("Pending callback correspondence differs")
    delay=[s-p for p,s in zip(pending,starts)]
    durations=[e-s for e,s in zip(ends,starts)]
    prior=[]
    for i in range(1,len(pending)):
        t=pending[i]
        if starts[i-1]<=t<ends[i-1]:
            prior.append({"frame":i,"pending_cycle":t,"prior_timer_entry":starts[i-1],
                          "prior_timer_exit":ends[i-1],"prior_duration":durations[i-1],
                          "next_timer_entry":starts[i],"delay_cycles":delay[i]})
    gate_overlap=[]
    for i,t in enumerate(pending):
        for (a,ch,on),(b,c2,off) in zip(gates[::2],gates[1::2]):
            if ch!=c2 or on!=1 or off!=0 or b<=a:
                raise ValueError("Unpaired gate ISR callback")
            if a<=t<b:
                gate_overlap.append({"frame":i,"gate_lane":ch,"pending_cycle":t,
                                     "gate_entry":a,"gate_exit":b,"timer_entry":starts[i],
                                     "delay_cycles":delay[i]})
    if not prior or not gate_overlap or max(durations)<=800:
        raise ValueError("Expected holdout deadline refusal absent")
    return {"startup_pending_cycles":early,"timer_pending_callbacks":len(pending),
            "timer_started_callbacks":len(starts),"timer_ended_callbacks":len(ends),
            "nonzero_pending_to_ISR_entry_delays":sum(d>0 for d in delay),
            "pending_to_ISR_entry_cycles_min_max":[min(delay),max(delay)],
            "pending_interval_cycles":dict(Counter(b-a for a,b in zip(pending,pending[1:]))),
            "timer_ISR_duration_over_800_cycles":sum(v>800 for v in durations),
            "timer_pending_during_prior_timer_ISR":prior,
            "timer_pending_during_gate_ISR":gate_overlap,"nominal_period_cycles":800,
            "one_to_one_observed_callback_count":True}


def measure(elf,simavr):
    lib=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(lib.read_bytes()).hexdigest()!=LIB_SHA:
        raise ValueError("Exact executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):
        raise ValueError("Pinned simulator source differs")
    r=json.loads(HOLDOUT.read_bytes());base=(ROOT/"scripts/len_envelope2_avr_holdout_probe.c").read_bytes()
    seam=b'    hook(timer+AVR_INT_IRQ_RUNNING,"running");'
    if r["exact_trace_sha256"]!=BASE_TRACE or sha256(base).hexdigest()!=r["harness_source_sha256"] or base.count(seam)!=1:
        raise ValueError("Exact prior holdout harness differs")
    instrumented=base.replace(seam,seam+b'\n    hook(timer+AVR_INT_IRQ_PENDING,"pending");')
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/"probe.c";src.write_bytes(instrumented);exe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(src),"-L"+str(lib.parent),
                        "-Wl,-rpath,"+str(lib.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        raw=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
        repeat=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
    filtered=b"".join(line for line in raw.splitlines(keepends=True) if not line.startswith(b"pending,"))
    if raw!=repeat or sha256(filtered).hexdigest()!=BASE_TRACE:
        raise ValueError("Instrumentation changed the prior trace")
    return {"scope":"reconstructed_AVR_holdout_timer_pending_callback_attribution",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "original_holdout_harness_sha256":sha256(base).hexdigest(),
            "instrumented_harness_sha256":sha256(instrumented).hexdigest(),
            "prior_holdout_trace_sha256":BASE_TRACE,"filtered_trace_sha256":sha256(filtered).hexdigest(),
            "raw_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True,"observations":parse(raw),
            "all_deadlines_qualified":False,"hardware_missed_interrupts_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--elf",type=Path,required=True);p.add_argument("--simavr",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
