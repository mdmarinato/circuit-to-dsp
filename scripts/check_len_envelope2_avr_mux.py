"""Observe reconstructed AVR ADC register values and final ADSR parameter RAM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_envelope2_avr_idle import ELF_SHA, LIB_SHA, SIM_REV
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory, TABLES
from scripts.check_len_envelope2_core_reference import ReferenceEnvelope

# Exact ELF CP499 AVR symbol/DWARF layout: envelope1 0x270, envelope2 0x250,
# each 32 bytes; fields attack/decay/sustain/release/log at 0/4/8/10/14.
ADDRESSES = [0x270, 0x250]
FIELDS = [(0,4),(4,4),(8,2),(10,4),(14,1)]
CHANNELS = [0,1,4,5,2,3,4,5]
SELECT = [1]*4+[0]*4
MILLIVOLTS = [100,200,1000,2000,300,400,3000,4000]
WRONG_MILLIVOLTS = [100,200,3000,4000,300,400,1000,2000]


def parse(raw, tables, wrong=False):
    triggers, regs, muxes, memories = [], [], [], {}
    for line in raw.decode().splitlines():
        cols = line.split(",")
        name = cols[0]
        if name == "adc_trigger":
            triggers.append(tuple(map(int,cols[1:])))
        elif name == "adc_register":
            regs.append(tuple(map(int,cols[1:])))
        elif name == "mux":
            muxes.append(tuple(map(int,cols[1:])))
        elif name == "ram":
            ch,*mem = map(int,cols[1:])
            if ch in memories or len(mem)!=32 or not all(0<=x<=255 for x in mem):
                raise ValueError("Bad ADSR memory observation")
            memories[ch] = bytes(mem)
    if len(triggers)!=24 or len(regs)!=24 or len(muxes)!=6 or set(memories)!={0,1}:
        raise ValueError("Incomplete ADC or RAM observation")
    inputs = WRONG_MILLIVOLTS if wrong else MILLIVOLTS
    expect = [(c,s,m) for c,s,m in zip(CHANNELS,SELECT,inputs)]*3
    if [(c,s,m) for t,c,s,m in triggers] != expect:
        raise ValueError("Mux routing differs from requested test")
    if [v for t,v,p in muxes] != SELECT[::4]*3:
        raise ValueError("Mux select events differ")
    codes = [m*1023//5000 for m in inputs]
    for (t,c,s,m),(t2,c2,s2,v),code in zip(triggers,regs,codes*3):
        if (c,s,v)!=(c2,s2,code) or t2<t:
            raise ValueError("ADC register conversion differs")
    controls, expected = [], []
    for ch in (0,1):
        mem = memories[ch]
        actual = [int.from_bytes(mem[o:o+n],"little") for o,n in FIELDS]
        # Verify the expected pin constants and idle state in exact symbol memory.
        if list(mem[26:]) != ([0,1,4,5,4,2] if ch==0 else [2,3,4,5,7,3]) or any(mem[15:26]):
            raise ValueError("Incorrect symbol binding or non-idle state")
        a,d,s,r = codes[4*ch:4*ch+4]
        ref = ReferenceEnvelope(tables)
        ref.controls(a,d,s,r,ch)
        want = [ref.a,ref.d,ref.s,ref.r,int(ref.log)]
        if actual!=want:
            raise ValueError("AVR RAM parameter values disagree with independent reference")
        controls.append(actual)
        expected.append([a,d,s,r,ch])
    return {"completed_control_tasks": 3, "ADC_conversions": len(regs),
            "select_transitions": len(muxes), "adc_codes_in_task_order": codes,
            "decoded_RAM_parameters": controls, "reference_input_events": expected,
            "task_start_cycles": [t for t,v,p in muxes if v==1],
            "all_register_codes_match_ideal_simavr_quantization": True,
            "actual_final_RAM_matches_independent_reference": True}


def measure(directory, elf, simavr):
    files = pinned(directory); tables=inventory(files[TABLES])
    lib = simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(lib.read_bytes()).hexdigest()!=LIB_SHA:
        raise ValueError("Exact executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):
        raise ValueError("Pinned simulator source differs")
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/"probe"
        src=ROOT/"scripts/len_envelope2_avr_mux_probe.c"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(src),
                        "-L"+str(lib.parent),"-Wl,-rpath,"+str(lib.parent),"-lsimavr","-o",str(exe)],
                       check=True,timeout=45)
        def run(mode):
            return subprocess.check_output([str(exe),str(elf),str(mode)],timeout=45)
        raw,repeat,mutant=run(0),run(0),run(1)
    if raw!=repeat:
        raise ValueError("Exact mux trace repeat differs")
    correct=parse(raw,tables)
    swapped=parse(mutant,tables,wrong=True)
    if correct["decoded_RAM_parameters"]==swapped["decoded_RAM_parameters"]:
        raise ValueError("Swapped mux stimulus did not affect RAM")
    try:
        parse(mutant,tables)
    except ValueError:
        pass
    else:
        raise ValueError("Swapped mux accepted as original")
    return {"scope":"reconstructed_AVR_emulated_ADC_and_control_parameter_RAM",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "harness_source_sha256":sha256(src.read_bytes()).hexdigest(),
            "exact_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True,
            "nominal_synthetic_reference_mV":5000,"emulated_cycles":3200000,
            "RAM_symbol_addresses":ADDRESSES,"RAM_member_offset_bytes":FIELDS,
            "observed":correct,"actual_wrong_mux":swapped,
            "wrong_mux_trace_sha256":sha256(mutant).hexdigest(),"wrong_mux_refused_as_original":True,
            "ADC_register_observation_is_firmware_read_timing":False,
            "active_ADSR_frames_verified":False,"physical_fidelity":"not_run",
            "whole_circuit_DSP_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("directory","elf","simavr"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
