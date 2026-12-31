"""Separate actual translated TL074 signal diagnostic on exact Bus Driver.

Original manufacturer model execution is attempted and retained separately.
No package interaction, actual diode rails, switch dynamics, bus contention,
or physical qualification. Explicit fixed contacts and bench loads.
"""
import argparse
import ctypes as c
import itertools
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_ideal import signal_rows,expected,source_review,audit,STATES,SOURCE_OHMS,FREQS,LOADS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_deck,ac_responses
from circuit2dsp.spice_runtime import load_spice

LIMITS=(.001,.05)
IDLE_LIMIT=1e-8
OUT_PROBES=PROBES[2:8]


def vendor_deck(model,mask,closed,driver,rs,rail):
    return "\n".join([*signal_rows(mask,closed,driver,rs,model=True,rail=rail),model.strip(),".end",""])


def original_worker(lines):
    """Capture parser diagnostics without copying vendor statements."""
    logs=[]
    cbtype=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def collect(line,_ident,_user):
        logs.append(line.decode(errors="replace"));return 0
    cb=cbtype(collect);lib=load_spice()
    lib.ngSpice_Init.argtypes=[cbtype,*([c.c_void_p]*6)]
    if lib.ngSpice_Init(cb,None,None,None,None,None,None)!=0:raise RuntimeError("ngspice initialization failed")
    lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes=[c.c_char_p]
    a=(c.c_char_p*(len(lines)+1))(*(v.encode("ascii") for v in lines),None)
    circ=lib.ngSpice_Circ(a);ac=lib.ngSpice_Command(b"ac lin 1 1000 1000") if circ==0 else None
    selected=[v for v in logs if v.startswith(("stderr MIF-ERROR","stderr Error:","stderr Error on line:"))]
    return {"status":"refused" if circ or ac or selected else "no_reported_error_not_qualified",
            "circuit_command_status":circ,"AC_command_status":ac,"diagnostics":selected}


def original_attempt(model):
    d=vendor_deck(model,(True,True),True,0,1000,15)
    try:
        q=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--original-worker"],cwd=ROOT,
                         input=json.dumps(ac_deck(d).strip().splitlines()),text=True,capture_output=True,timeout=30,check=True)
        result=json.loads(q.stdout)
    except (subprocess.SubprocessError,ValueError):
        return {"status":"refused","reason":"isolated original diagnostic worker failed"}
    if result["status"]!="refused":
        try:
            a=ac_responses({"original":d},(1000,),probes=("cvfront","buscv"))["original"]
            result.update(status="observed_not_independently_qualified",output=[[[v.real,v.imag] for v in row] for row in a])
        except ValueError:result.update(status="refused",reason="original AC result unavailable")
    return result


def measure(directory,model_path):
    source=source_review(directory);audit(source["ledger"]);original=model_bytes(model_path,TL074_SHA)
    refusal=original_attempt(original);translated=translate_linear_poly(original)
    cases=list(itertools.product((12,15),STATES,(False,True),(0,1),SOURCE_OHMS))
    actual=ac_responses({str(i):vendor_deck(translated,mask,closed,driver,rs,rail)
                         for i,(rail,mask,closed,driver,rs) in enumerate(cases)},FREQS,probes=OUT_PROBES)
    rows=[]
    for i,(rail,mask,closed,driver,rs) in enumerate(cases):
        obs=np.asarray(actual[str(i)]);theory=expected(mask,closed,driver,rs)[2:8]
        for j,port in enumerate(OUT_PROBES):
            target=theory[j];v=obs[:,j]
            row={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"driver":driver,"source_ohm":rs,"port":port,
                 "ideal_expected_v":float(target),"observed_AC_v":[[float(x.real),float(x.imag)] for x in v],
                 "active":bool(abs(target)>1e-12)}
            if row["active"]:
                ratio=v/target;g=float(np.max(abs(20*np.log10(abs(ratio)))));p=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(max_gain_error_db=g,max_phase_error_deg=p,matches_ideal=g<=LIMITS[0] and p<=LIMITS[1])
            else:
                idle=float(np.max(abs(v)));row.update(max_idle_v=idle,matches_ideal=idle<=IDLE_LIMIT)
            rows.append(row)
    return {"scope":"translated_TL074_bus_driver_fixed_signal_AC_only","source_coverage":source["coverage"],"TL074_SHA":TL074_SHA,
            "original_attempt":refusal,"actual_vendor_model_qualified":False,"frequency_hz":FREQS,
            "source_ohm":SOURCE_OHMS,"bench_load_ohm":LOADS,"output_probes":OUT_PROBES,"gain_phase_limits":LIMITS,
            "idle_limit_v":IDLE_LIMIT,"basis_cases":len(cases),"AC_output_observations":len(cases)*len(FREQS)*len(OUT_PROBES),
            "results":rows,"actual_power_qualified":False,"bus_interaction_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path)
    p.add_argument("--tl074",type=Path);p.add_argument("--original-worker",action="store_true");a=p.parse_args()
    if a.original_worker:print(json.dumps(original_worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
    else:p.error("Require original source and TL074 model paths.")
