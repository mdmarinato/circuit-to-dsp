"""Pinned Attenuverter ideal DC offset/gain and normal-contact scope.

Exact resistor and potentiometer topology; fixed ideal +/-5 V reference
and zero-ohm bench inputs, not LM4040 or TL074 actual behavior. Offset
wipers are loaded by the original 200 kΩ summing resistors. Predictions
outside nominal +/-12 V are reported as ideal algebra, not clipping or an
operating rating. One fresh ngspice process per point.
"""
import argparse
import ctypes as c
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_codex_5f1_dc import Vec
from scripts.check_len_attenuverter_ideal_signal import deck,audit,source_review,POT,LOAD

BOUNDARIES=(((.1,.9),(.1,.9),(-2.,1.5)),((.5,.5),(.25,.5),(3.,-1.25)),((.9,.1),(.9,.1),(-1.,2.)))
PROBES=("in1","in2","off1","off2","out1","out2","raw1","raw2")
LIMIT=2e-6


def dc_deck(mask,gain,offset,inputs):
    if (tuple(gain),tuple(offset),tuple(inputs)) not in BOUNDARIES:
        raise ValueError("Unreviewed ideal DC boundary.")
    j1,j3,j2=mask
    source=deck(mask,gain,1)
    for index,plug,value in ((1,j1,inputs[0]),(2,j3,inputs[1])):
        if plug:
            marker=f"VIN{index} in{index} 0 AC {int(index==1)}\n"
            if source.count(marker)!=1:raise ValueError("Input source seam differs.")
            source=source.replace(marker,f"VIN{index} in{index} 0 DC {value:.17g}\n")
    for index,frac in ((2,offset[0]),(4,offset[1])):
        suffix=index//2
        for terminal,node,value in (("TOP","refp",POT*(1-frac)),("BOT","refn",POT*frac)):
            marker=(f"RV{index}TOP refp off{suffix} 50k\n" if terminal=="TOP"
                    else f"RV{index}BOT off{suffix} refn 50k\n")
            if source.count(marker)!=1:raise ValueError("Offset pot seam differs.")
            line=(f"RV{index}TOP refp off{suffix} {value:.17g}\n" if terminal=="TOP"
                  else f"RV{index}BOT off{suffix} refn {value:.17g}\n")
            source=source.replace(marker,line)
    rows=source.splitlines()
    if rows[0]!=".netlist" or rows[-1]!=".end":raise ValueError("Incomplete DC deck.")
    return ["Pinned Attenuverter ideal DC point",*rows[1:-1],".op",".end"]


def loaded_offset(q):
    if type(q) not in (int,float) or not math.isfinite(q) or not 0<q<1:
        raise ValueError("Require internal resistance fraction.")
    top=POT*(1-q);bottom=POT*q
    return (5/top-5/bottom)/(1/top+1/bottom+1/200000)


def expected(mask,gain,offset,inputs):
    j1,j3,j2=mask
    x1=inputs[0] if j1 else 5.
    x2=inputs[1] if j3 else x1
    g1,g2=(2-4*POT*f/(POT+33200) for f in gain)
    o1,o2=map(loaded_offset,offset)
    raw1=g1*x1-o1;d=LOAD/(LOAD+51);out1=raw1*d
    raw2=g2*x2-o2+(0 if j2 else out1);out2=raw2*d
    return np.array((x1,x2,o1,o2,out1,out2,raw1,raw2))


def worker(lines):
    if not isinstance(lines,list) or not all(type(x) is str and "\n" not in x for x in lines) or lines[-2:]!=[".op",".end"]:
        raise ValueError("Invalid authored operating-point deck.")
    logs=[]
    callback_type=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def collect(line,_ident,_user):logs.append(line.decode(errors="replace"));return 0
    cb=callback_type(collect);lib=load_spice()
    lib.ngSpice_Init.argtypes=[callback_type,*([c.c_void_p]*6)]
    if lib.ngSpice_Init(cb,None,None,None,None,None,None)!=0:raise RuntimeError("ngspice initialization failed.")
    lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes=[c.c_char_p]
    lib.ngGet_Vec_Info.argtypes=[c.c_char_p];lib.ngGet_Vec_Info.restype=c.POINTER(Vec)
    a=(c.c_char_p*(len(lines)+1))(*(r.encode("ascii") for r in lines),None)
    if lib.ngSpice_Circ(a)!=0 or lib.ngSpice_Command(b"run")!=0:raise RuntimeError("DC point refused.")
    vals=[]
    for name in PROBES:
        v=lib.ngGet_Vec_Info(name.encode())
        if not v or v.contents.length!=1 or not v.contents.real:raise RuntimeError("Missing real DC point: "+name)
        value=float(v.contents.real[0])
        if not math.isfinite(value):raise RuntimeError("Nonfinite DC point.")
        vals.append(value)
    return {"values":vals,"warnings":[l for l in logs if "warning" in l.lower() or "error" in l.lower()]}


def measure(directory):
    audit(source_review(directory)["ledger"])
    results=[]
    for mask,(gain,offset,inputs) in itertools.product(itertools.product((False,True),repeat=3),BOUNDARIES):
        result=subprocess.run([sys.executable,"-m","scripts.check_len_attenuverter_ideal_dc","--worker"],
                              input=json.dumps(dc_deck(mask,gain,offset,inputs)),text=True,capture_output=True,
                              cwd=ROOT,timeout=45,check=True)
        measured=json.loads(result.stdout)
        exp=expected(mask,gain,offset,inputs)
        actual=np.array(measured["values"])
        error=float(np.max(abs(actual-exp)))
        results.append({"mask":mask,"gain_fraction":gain,"offset_fraction":offset,"external_inputs_v":inputs,
                        "expected_v":exp.tolist(),"measured_v":actual.tolist(),"max_error_v":error,
                        "ideal_raw_exceeds_nominal_rail":bool(np.any(abs(exp[-2:])>12)),
                        "diagnostic_warnings":measured["warnings"],"pass":error<=LIMIT})
    return {"scope":"dual_attenuverter_ideal_fixed_offset_and_gain_DC_only","probes":PROBES,
            "ideal_reference_v":[-5,5],"nominal_rail_v":12,"absolute_limit_v":LIMIT,
            "cases":len(results),"DC_observations":len(results)*len(PROBES),
            "passed":sum(x["pass"] for x in results),
            "outside_nominal_rail_cases":sum(x["ideal_raw_exceeds_nominal_rail"] for x in results),
            "max_error_v":max(x["max_error_v"] for x in results),"results":results,
            "actual_reference_qualified":False,"actual_TL074_qualified":False,
            "clipping_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true")
    a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    else:
        if not a.directory:p.error("Require pinned source directory.")
        print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
