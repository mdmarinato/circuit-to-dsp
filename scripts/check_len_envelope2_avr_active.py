"""Compare actual gated AVR SPI words with independent integer envelope states.

Logical emulator event alignment, including ISR latency and a trailing
incomplete interrupt. No real clock, ADC, DAC or full hardware qualification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_avr_idle import ELF_SHA, SIM_REV, LIB_SHA
from scripts.check_len_envelope2_avr_mux import CHANNELS, SELECT, MILLIVOLTS, FIELDS
from scripts.check_len_envelope2_core_reference import ReferenceEnvelope
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory, TABLES

DRIVES=[(2000150,0,1),(2080450,1,1),(2160150,0,0),(2240450,1,0),(2400150,0,1),(2480450,0,0)]
CODES=[m*1023//5000 for m in MILLIVOLTS]


def measure_trace(raw,tables,*,drives_expected=DRIVES,millivolts=MILLIVOLTS,curves=(0,1),details=False):
    from collections import Counter
    codes=[m*1023//5000 for m in millivolts]
    phases=[Counter(),Counter()]
    memories={}
    st=[ReferenceEnvelope(tables),ReferenceEnvelope(tables)]
    for ch in (0,1):st[ch].controls(*codes[ch*4:ch*4+4],curves[ch])
    frames, wants, starts, ends, drives, gate_events, triggers, regs = [],[],[],[],[],[],[],[]
    active=gate=None
    trailing=None
    for line in raw.decode().splitlines():
        r=line.split(","); name=r[0]
        if name=="adc_trigger":triggers.append(tuple(map(int,r[1:])))
        elif name=="adc_register":regs.append(tuple(map(int,r[1:])))
        elif name=="ram":
            ch,*mem=map(int,r[1:]); memories[ch]=bytes(mem)
        elif name=="gate_drive":
            t,ch,g=map(int,r[1:]);drives.append((t,ch,g))
        elif name=="gate_isr":
            t,ch,v,g=map(int,r[1:])
            if v==1 and active is None and gate is None:
                gate=(t,ch,g)
            elif v==0 and gate is not None and gate[1:]==(ch,g):
                st[ch].gate(g)
                gate_events.append((gate[0],t,ch,g,len(frames)))
                gate=None
            else:raise ValueError("Overlapping or unpaired gate ISR")
        elif name=="running":
            t,v,p=map(int,r[1:])
            if v==1 and active is None and gate is None:
                active=[];starts.append(t)
            elif v==0 and active is not None:
                got,want=frame(active,st)
                frames.append(got);wants.append(want);ends.append(t)
                for ch,s in enumerate(st):
                    phases[ch][s.phase]+=1
                    s.tick()
                active=None
            else:raise ValueError("Overlapping or unpaired timer ISR")
        elif name in ("spi","cs","ldac"):
            t,v,p=map(int,r[1:])
            if name=="spi" and (active is None or p&5!=1):
                raise ValueError("SPI outside selected inhibited DAC")
            if active is not None:
                active.append((name,v))
    if gate is not None or len(drives)!=len(drives_expected) or len(gate_events)!=len(drives_expected):
        raise ValueError("Incomplete actual gate traces")
    for (nom,ch,g),(t,c1,g1),(en,ex,c2,g2,idx) in zip(drives_expected,drives,gate_events):
        if (ch,g)!=(c1,g1) or (ch,g)!=(c2,g2) or not nom<=t<=nom+3 or not t<=en<=ex:
            raise ValueError("Gate stimulus or actual ISR mismatch")
    if active is not None:
        got,want=frame(active,st)
        trailing={"SPI_words":list(got),"reference_words":list(want),"ISR_completed":False}
    if (len(starts)!=len(frames)+(1 if trailing else 0) or (not details and not trailing) or len(triggers)<24
            or len(triggers)!=len(regs) or len(regs)%8 or regs[15][0]>=drives[0][0]):
        raise ValueError("Unexpected bounded trace population")
    for i,((t,c,s,m),(t2,c2,s2,v)) in enumerate(zip(triggers,regs)):
        n=i%8
        if (c,s,m)!=(CHANNELS[n],SELECT[n],millivolts[n]) or (c2,s2,v)!=(c,s,codes[n]) or t2<t:
            raise ValueError("Control values differ from independent bound input")
    mismatch=sum(g!=w for g,w in zip(frames,wants))
    if mismatch:raise ValueError("Complete SPI frames disagree with independent reference")
    shifted=sum(g!=w for g,w in zip(frames[1:],wants[:-1]))
    swapped=sum((a&4095)!=(b&4095) for a,b in frames)
    if not shifted or not swapped:raise ValueError("Degenerate active trace negative controls")
    intervals=[b-a for a,b in zip(starts,starts[1:])]
    durations=[b-a for a,b in zip(starts,ends)]
    out={"completed_frames":len(frames),"exact_lane_comparisons":len(frames)*2,
            "active_frames":sum(bool((a&4095) or (b&4095)) for a,b in frames),
            "mismatched_frames":mismatch,"one_frame_shift_differences":shifted,
            "swapped_lane_differences":swapped,"trailing_bounded_frame":trailing,
            "timer_ISR_start_interval_cycles_min_max":[min(intervals),max(intervals)],
            "timer_ISR_duration_cycles_min_max":[min(durations),max(durations)],
            "actual_GATE_drive_to_ISR_entry_cycles":[e[0]-d[0] for e,d in zip(gate_events,drives)],
            "actual_gate_ISR_events":[list(e) for e in gate_events],
            "ADC_register_observations":len(regs),"actual_timer_start_events":len(starts)}
    if details:
        final=[]
        for ch,s in enumerate(st):
            mem=memories.get(ch,b"")
            if len(mem)!=32:raise ValueError("Missing exact final RAM state")
            vals=[int.from_bytes(mem[o:o+n],"little") for o,n in FIELDS]
            if vals!=[s.a,s.d,s.s,s.r,int(s.log)]:
                raise ValueError("Final AVR control RAM differs")
            state=int.from_bytes(mem[16:18],"little")
            out_value=int.from_bytes(mem[22:24],"little")
            if state!=0 or out_value!=0 or s.phase!="off" or s.out!=0:
                raise ValueError("Final actual/reference release not off")
            final.append({"AVR_state":state,"AVR_output":out_value,"reference_state":s.phase,"reference_output":s.out})
        out.update({"complete_reference_phase_counts":[dict(x) for x in phases],"final_state":final})
    return out


def frame(events,st):
    names=[k for k,v in events]
    if names!=["ldac","cs","spi","spi","cs","cs","spi","spi","cs","ldac"]:
        raise ValueError("Incomplete DAC byte sequence")
    if [v for k,v in events if k!="spi"]!=[1,0,1,0,1,0]:
        raise ValueError("Incorrect CS or LDAC sequence")
    b=[v for k,v in events if k=="spi"]
    got=(b[0]*256+b[1],b[2]*256+b[3])
    want=(0x9000|st[0].out,0x1000|st[1].out)
    if any(not 0<=s.out<=4095 for s in st):
        raise ValueError("Independent envelope outside nominal code range")
    return got,want


def measure(directory,elf,simavr):
    tables=inventory(pinned(directory)[TABLES]);lib=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(lib.read_bytes()).hexdigest()!=LIB_SHA:
        raise ValueError("Exact executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):
        raise ValueError("Pinned simulator source differs")
    src=ROOT/"scripts/len_envelope2_avr_active_probe.c"
    with TemporaryDirectory() as t:
        exe=Path(t)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(src),"-L"+str(lib.parent),
                        "-Wl,-rpath,"+str(lib.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        raw=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
        repeat=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
    if raw!=repeat:raise ValueError("Exact active trace repeat differs")
    observed=measure_trace(raw,tables)
    if observed["trailing_bounded_frame"]["SPI_words"]!=observed["trailing_bounded_frame"]["reference_words"]:
        raise ValueError("Trailing observed words disagree")
    return {"scope":"reconstructed_AVR_gated_SPI_frames_vs_independent_integer_reference",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "harness_source_sha256":sha256(src.read_bytes()).hexdigest(),
            "exact_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True,"observed":observed,
            "emulated_clock_Hz":16000000,"emulated_cycle_bound":4000000,
            "physical_SCK_edges_measured":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","elf","simavr"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
