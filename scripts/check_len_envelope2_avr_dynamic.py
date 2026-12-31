"""Compare actual AVR sequential sustain updates and independent state boundaries."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_avr_active import frame, ELF_SHA, LIB_SHA, SIM_REV
from scripts.check_len_envelope2_avr_mux import CHANNELS,SELECT
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory,TABLES
from scripts.check_len_envelope2_core_reference import ReferenceEnvelope

MV=[75,125,3500,100,150,175,750,50]
NEW_MV=[75,125,1500,100,150,175,3000,50]
OLD=[m*1023//5000 for m in MV]
NEW=[m*1023//5000 for m in NEW_MV]
FIELDS=[(0,4),(4,4),(8,2),(10,4),(14,1),(16,2),(18,4),(22,2),(24,2)]
PHASE={"off":0,"attack":1,"decay":2,"sustain":3,"release":4}
DRIVES=[(2000459,0,1),(2010850,1,1),(2800450,0,0),(2840410,1,0),(3000450,0,1),(3200450,0,0)]


def decode(blob):
    if len(blob)!=26:raise ValueError("RAM boundary length differs")
    return [int.from_bytes(blob[o:o+n],"little") for o,n in FIELDS]


def set_controls(state,ch,codes):
    state.controls(*codes[ch*4:ch*4+4],1-ch)


def vector(s):
    return [s.a,s.d,s.s,s.r,int(s.log),PHASE[s.phase],s.pos,s.out,s.offset]


def parse(raw,tables):
    st=[ReferenceEnvelope(tables),ReferenceEnvelope(tables)]
    mutant=[ReferenceEnvelope(tables),ReferenceEnvelope(tables)]
    for ch in (0,1):
        set_controls(st[ch],ch,OLD);set_controls(mutant[ch],ch,OLD)
    entry=exit_state=actual=None
    count=shifted=active=0
    updates=[];switched=set();triggers=[];registers=[];drives=[];gate_active=None;gates=[]
    for line in raw.decode().splitlines():
        r=line.split(",");kind=r[0]
        if kind=="adc_trigger":triggers.append(tuple(map(int,r[1:])))
        elif kind=="adc_register":registers.append(tuple(map(int,r[1:])))
        elif kind=="gate_drive":drives.append(tuple(map(int,r[1:])))
        elif kind in ("entry_ram","exit_ram"):
            c,*vals=map(int,r[1:])
            if c<2000000:continue
            blob=bytes(vals);obs=[decode(blob[:26]),decode(blob[26:])]
            if kind=="entry_ram":
                if entry is not None or gate_active is not None:raise ValueError("Overlapping RAM entry")
                entry=(c,obs)
                for ch,s in enumerate(st):
                    if obs[ch][2]!=s.s:
                        if ch in switched or c<2200000 or obs[ch][2]!=4*NEW[ch*4+2]:
                            raise ValueError("Unexpected or torn sustain control")
                        set_controls(s,ch,NEW);switched.add(ch)
                        updates.append({"lane":ch,"entry_cycle":c,"frame":count,"sustain":s.s})
                        if len(updates)==1:
                            for k in (0,1):set_controls(mutant[k],k,NEW)
                if obs!=[vector(s) for s in st]:raise ValueError("Independent entry RAM differs")
            else:exit_state=(c,obs)
        elif kind=="gate_isr":
            tick,ch,v,g=map(int,r[1:])
            if tick<2000000:continue
            if v==1 and gate_active is None and actual is None:gate_active=(tick,ch,g)
            elif v==0 and gate_active is not None and (ch,g)==gate_active[1:]:
                st[ch].gate(g);mutant[ch].gate(g)
                gates.append((gate_active[0],tick,ch,g,count));gate_active=None
            else:raise ValueError("Overlapping gate ISR")
        elif kind=="running":
            tick,v,pb=map(int,r[1:])
            if tick<2000000:continue
            if v==1:
                if entry is None or entry[0]!=tick or actual is not None:raise ValueError("Missing timer entry snapshot")
                actual=[]
            elif actual is not None:
                got,want=frame(actual,st)
                if got!=want:raise ValueError("Independent SPI output differs")
                shifted+=got!=(0x9000|mutant[0].out,0x1000|mutant[1].out)
                active+=bool((got[0]&4095) or (got[1]&4095))
                for s in st+mutant:s.tick()
                if exit_state is None or exit_state[0]!=tick or exit_state[1]!=[vector(s) for s in st]:
                    raise ValueError("Independent exit RAM differs")
                count+=1;entry=exit_state=actual=None
        elif kind in ("spi","cs","ldac") and actual is not None:
            _,tick,v,p= r
            if kind=="spi" and int(p)&5!=1:raise ValueError("SPI outside selected inhibited DAC")
            actual.append((kind,int(v)))
    if actual is not None or entry is not None or gate_active is not None or switched!={0,1} or len(gates)!=len(DRIVES) or len(drives)!=len(DRIVES) or not shifted:
        raise ValueError("Incomplete dynamic comparison")
    for (nom,ch,g),(at,c1,g1),(en,ex,c2,g2,idx) in zip(DRIVES,drives,gates):
        if (ch,g)!=(c1,g1) or (ch,g)!=(c2,g2) or not nom<=at<=nom+3 or not at<=en<=ex:
            raise ValueError("Unexpected actual gate stimulus")
    if len(triggers)!=len(registers) or len(triggers)%8 or len(triggers)<32:
        raise ValueError("Incomplete control register events")
    for i,((tick,c,s,m),(t2,c2,s2,v)) in enumerate(zip(triggers,registers)):
        n=i%8;want=(MV if tick<2200000 else NEW_MV)[n]
        if (c,s,m)!=(CHANNELS[n],SELECT[n],want) or (c2,s2,v)!=(c,s,want*1023//5000) or t2<tick:
            raise ValueError("Unexpected ADC route or quantization")
    return {"compared_frames":count,"exact_SPI_lane_comparisons":2*count,"active_frames":active,
            "exact_RAM_state_vectors":4*count,"exact_RAM_scalar_comparisons":36*count,
            "sequential_sustain_updates":updates,"simultaneous_update_mutant_different_frames":shifted,
            "actual_gate_ISR_events":[list(g) for g in gates],"ADC_register_observations":len(registers),
            "no_observed_torn_sustain_at_compared_ISR_boundaries":True}


def measure(directory,elf,simavr):
    tables=inventory(pinned(directory)[TABLES])
    lib=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(lib.read_bytes()).hexdigest()!=LIB_SHA:
        raise ValueError("Exact executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):
        raise ValueError("Pinned simulator source differs")
    src=ROOT/"scripts/len_envelope2_avr_dynamic_probe.c"
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(src),"-L"+str(lib.parent),
                        "-Wl,-rpath,"+str(lib.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        raw=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
        repeat=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
    if raw!=repeat:raise ValueError("Dynamic scenario repeat differs")
    return {"scope":"exact_reconstructed_AVR_dynamic_sustain_control_state_boundary_comparison",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "harness_source_sha256":sha256(src.read_bytes()).hexdigest(),
            "exact_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True,
            "synthetic_sustain_control_change_cycle":2200000,"initial_control_mV":MV,"updated_control_mV":NEW_MV,
            "comparison_start_cycle":2000000,"observed":parse(raw,tables),
            "all_parameter_writes_atomic_verified":False,"all_deadlines_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","elf","simavr"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
