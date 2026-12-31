"""Translated TL072 DC with imposed typical LED voltage constraints.

An ideal voltage source imposes only a reviewed typical forward-drop point;
it is explicitly not a diode model. If solved feedback current differs from
the current underlying that chart point, refuse interpretation. Each deck
runs in a fresh ngspice process. No low-current, reverse, dynamic or physical
qualification.
"""
import argparse
import ctypes as c
import json
import math
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_codex_5f1_dc import Vec
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_led_compliance import measure as compliance_points

FEEDBACK_LIMIT_V=.01
CURRENT_LIMIT_MA=.01
PROBES=("in","inv","raw","vled#branch","vsig#branch")


def deck(model,rail,signal,drop):
    if rail not in (12,15) or not all(type(v) in (int,float) and math.isfinite(v) for v in (signal,drop)) or signal*drop<=0:
        raise ValueError("Require a signed, reviewed static voltage constraint.")
    return ["Adder indicator DC point with imposed typical LED drop",
            f"VP vplus 0 {rail}",f"VN vminus 0 {-rail}",f"VSIG in 0 {signal:.17g}",
            "XU3 in inv vplus vminus raw TL072",f"VLED raw inv {drop:.17g}","R21 inv 0 1k",
            *model.strip().splitlines(),".op",".end"]


def isolated_worker(lines):
    if not isinstance(lines,list) or not all(type(x) is str and "\n" not in x for x in lines) or lines[-2:]!=[".op",".end"]:
        raise ValueError("Invalid operating-point deck.")
    logs=[]
    callback_type=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def collect(line,_ident,_user):logs.append(line.decode(errors="replace"));return 0
    cb=callback_type(collect);lib=load_spice()
    lib.ngSpice_Init.argtypes=[callback_type,*([c.c_void_p]*6)]
    if lib.ngSpice_Init(cb,None,None,None,None,None,None)!=0:raise RuntimeError("ngspice initialization failed.")
    lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes=[c.c_char_p]
    lib.ngGet_Vec_Info.argtypes=[c.c_char_p];lib.ngGet_Vec_Info.restype=c.POINTER(Vec)
    a=(c.c_char_p*(len(lines)+1))(*(s.encode("ascii") for s in lines),None)
    if lib.ngSpice_Circ(a)!=0 or lib.ngSpice_Command(b"run")!=0:raise RuntimeError("Unable to calculate operating point.")
    out={}
    for name in PROBES:
        v=lib.ngGet_Vec_Info(name.encode())
        if not v or v.contents.length!=1 or not v.contents.real:raise RuntimeError("Missing single operating point: "+name)
        value=float(v.contents.real[0])
        if not math.isfinite(value):raise RuntimeError("Nonfinite operating point.")
        out[name]=value
    out["diagnostic_warnings"]=[line for line in logs if "warning" in line.lower() or "error" in line.lower()]
    return out


def observe(lines):
    try:
        r=subprocess.run([sys.executable,"-m","scripts.check_len_adder_led_dc","--worker"],
                         input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
        return {"status":"observed","values":json.loads(r.stdout)}
    except (subprocess.SubprocessError,ValueError) as e:
        # Preserve the refusal rather than filling missing values.
        detail=getattr(e,"stderr","") or str(e)
        return {"status":"refused","reason":detail[-600:]}


def measure(model):
    cases=compliance_points()["results"]
    rows=[]
    for p in cases:
        if "typical_required_output_v" not in p:continue
        signal=p["ideal_signal_v"];mag=abs(signal)
        lo,hi=(v-mag for v in p["required_output_magnitude_interval_v"])
        center=abs(p["typical_required_output_v"])-mag
        for label,v in (("reading_lower",lo),("graph_center",center),("reading_upper",hi)):
            r=observe(deck(model,p["rail_v"],signal,math.copysign(v,signal)))
            row={"rail_v":p["rail_v"],"signal_v":signal,"color":p["color"],"constraint":label,
                 "imposed_forward_drop_v":v,"ideal_feedback_status":p["status"],"observation":r,
                 "consistent_chart_current":False}
            if r["status"]=="observed":
                x=r["values"]
                ferr=abs(x["inv"]-signal)
                current=x["vled#branch"]*1000
                cerr=abs(current-signal)
                row.update(feedback_error_v=ferr,constrained_LED_current_mA=current,
                           current_error_mA=cerr,consistent_chart_current=ferr<=FEEDBACK_LIMIT_V and cerr<=CURRENT_LIMIT_MA)
            rows.append(row)
    return {"scope":"translated_TL072_with_imposed_typical_LED_voltage_DC_points_only",
            "feedback_limit_v":FEEDBACK_LIMIT_V,"current_limit_mA":CURRENT_LIMIT_MA,"source_resistor_ohm":1000,
            "observed_cases":sum(r["observation"]["status"]=="observed" for r in rows),"total_cases":len(rows),
            "consistent_chart_current":sum(r["consistent_chart_current"] for r in rows),"results":rows,
            "actual_LED_model_qualified":False,"original_vendor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path)
    p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(isolated_worker(json.load(sys.stdin)),allow_nan=False))
    else:
        if not a.directory or not a.tl072:p.error("Require exact source and TL072 model.")
        checked_source(a.directory);m=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
        print(json.dumps(measure(m),indent=2,allow_nan=False))
