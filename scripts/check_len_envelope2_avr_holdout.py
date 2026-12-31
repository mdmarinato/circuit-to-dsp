"""Disjoint actual AVR gate holdout with reversed curve modes and full release."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_avr_active import measure_trace, ELF_SHA, LIB_SHA, SIM_REV
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory,TABLES

DRIVES=[(2000459,0,1),(2010850,1,1),(2320450,0,0),(2340410,1,0),(2480450,0,1),(2560450,0,0)]
MV=[75,125,3500,100,150,175,750,50]
CURVES=(1,0)


def measure(directory,elf,simavr):
    tables=inventory(pinned(directory)[TABLES])
    lib=simavr/"simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest()!=ELF_SHA or sha256(lib.read_bytes()).hexdigest()!=LIB_SHA:
        raise ValueError("Exact executable identity differs")
    if subprocess.check_output(["git","-C",str(simavr),"rev-parse","HEAD"]).decode().strip()!=SIM_REV or subprocess.check_output(["git","-C",str(simavr),"diff","HEAD","--stat"]):
        raise ValueError("Pinned simulator source differs")
    src=ROOT/"scripts/len_envelope2_avr_holdout_probe.c"
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/"probe"
        subprocess.run(["gcc","-O2","-I"+str(simavr/"simavr/sim"),str(src),"-L"+str(lib.parent),
                         "-Wl,-rpath,"+str(lib.parent),"-lsimavr","-o",str(exe)],check=True,timeout=45)
        raw=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
        repeat=subprocess.check_output([str(exe),str(elf),"0"],timeout=45)
    if raw!=repeat:raise ValueError("Actual holdout repeat differs")
    result=measure_trace(raw,tables,drives_expected=DRIVES,millivolts=MV,curves=CURVES,details=True)
    if result["trailing_bounded_frame"] is not None:
        raise ValueError("Unexpected incomplete holdout boundary")
    return {"scope":"reconstructed_AVR_disjoint_full_release_holdout",
            "exact_ELF_sha256":ELF_SHA,"simavr_revision":SIM_REV,"simavr_library_sha256":LIB_SHA,
            "harness_source_sha256":sha256(src.read_bytes()).hexdigest(),
            "exact_trace_sha256":sha256(raw).hexdigest(),"repeat_exact":True,
            "stimulus_mV":MV,"curve_modes_log":CURVES,"scheduled_gates":DRIVES,
            "observed":result,"emulated_clock_Hz":16000000,"emulated_cycle_bound":4000000,
            "ISR_duration_exceeds_nominal_period":result["timer_ISR_duration_cycles_min_max"][1]>800,
            "all_deadlines_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("directory","elf","simavr"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
