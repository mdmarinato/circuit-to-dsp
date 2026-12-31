"""Forced ideal DC threshold and timing-current bench for the Dual Analog LFO.

Independent feedback/range voltage drivers, exact source passive network,
ideal virtual-ground timing port. This is NOT a free-running oscillator,
TL074 saturation model, BJT/LED load, startup or measured oscillation.
"""
import argparse,ctypes as c,itertools,json,math,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_codex_5f1_dc import Vec
from scripts.check_len_lfo_analog_topology import measure as topology
from scripts.check_len_lfo_analog_passive import FRACTIONS,LOADS

FEEDBACK=(-12.,-10.,-8.,8.,10.,12.)
RAIL=12.
PROBES=("rate","square","summing","i(vsense)")
LIMIT=1e-10


def threshold(feedback,rail=RAIL):
    return -100000*(feedback/200000+rail/4700000)


def deck(fraction,load,feedback,*,wrong_bias=False):
    if fraction not in FRACTIONS or load not in LOADS or feedback not in FEEDBACK:raise ValueError("Unreviewed forced boundary.")
    top=100000*(1-fraction);bottom=220+100000*fraction
    return ["Forced original LFO passive DC threshold",
            f"Vfeedback fb 0 DC {feedback:.17g}",f"VdriveRange rang 0 DC {threshold(feedback):.17g}",
            f"Vbias rail 0 DC {RAIL:.17g}","Rtiming rate vm 300k","Vsense vm 0 0",
            f"Rbottom rate 0 {bottom:.17g}",f"Rtop fb rate {top:.17g}" if top else "Vtop fb rate 0",
            "R5 fb square 11k","R6 square 0 10k",f"Rload square 0 {load}",
            "R2 rang summing 100k","R3 rail summing "+("470k" if wrong_bias else "4.7meg"),"R4 fb summing 200k",
            "C3 fb summing 47p",".op",".end"]


def worker(lines):
    if not isinstance(lines,list) or not all(type(x) is str and "\n" not in x for x in lines) or lines[-2:]!=[".op",".end"]:
        raise ValueError("Invalid forced DC deck.")
    logs=[];cbtype=c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
    def collect(line,_ident,_user):logs.append(line.decode(errors="replace"));return 0
    cb=cbtype(collect);lib=load_spice();lib.ngSpice_Init.argtypes=[cbtype,*([c.c_void_p]*6)]
    if lib.ngSpice_Init(cb,None,None,None,None,None,None)!=0:raise RuntimeError("ngspice initialization failed.")
    lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes=[c.c_char_p]
    lib.ngGet_Vec_Info.argtypes=[c.c_char_p];lib.ngGet_Vec_Info.restype=c.POINTER(Vec)
    a=(c.c_char_p*(len(lines)+1))(*(r.encode("ascii") for r in lines),None)
    if lib.ngSpice_Circ(a)!=0 or lib.ngSpice_Command(b"run")!=0:raise RuntimeError("DC point refused.")
    values=[]
    for name in PROBES:
        vec=lib.ngGet_Vec_Info(name.encode())
        if not vec or vec.contents.length!=1 or not vec.contents.real:raise RuntimeError("Missing exact real DC point "+name)
        value=float(vec.contents.real[0])
        if not math.isfinite(value):raise RuntimeError("Nonfinite DC point.")
        values.append(value)
    return {"values":values,"warnings":[l for l in logs if "warning" in l.lower() or "error" in l.lower()]}


def expect(fraction,load,feedback):
    top=100000*(1-fraction);bottom=220+100000*fraction
    rate_load=1/(1/bottom+1/300000)
    square_load=1/(1/10000+1/load)
    rate=feedback*rate_load/(top+rate_load)
    return [rate,feedback*square_load/(11000+square_load),0.,rate/300000]


def run(lines):
    proc=subprocess.run([sys.executable,"-m","scripts.check_len_lfo_analog_threshold","--worker"],
                        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(proc.stdout)


def measure(directory):
    source=topology(directory)
    if len(source["channels"])!=2 or source["coverage"]["contacts"]!=234:raise ValueError("Exact source review differs.")
    rows=[]
    for f,l,v in itertools.product(FRACTIONS,LOADS,FEEDBACK):
        result=run(deck(f,l,v));target=expect(f,l,v)
        error=float(np.max(abs(np.array(result["values"])-target)))
        rows.append({"resistance_fraction":f,"square_load_ohm":l,"forced_feedback_v":v,
                     "forced_range_threshold_v":threshold(v),"expected":target,"measured":result["values"],
                     "warnings":result["warnings"],"max_error":error,"pass":error<=LIMIT})
    altered=run(deck(.5,100000,10.,wrong_bias=True))
    err=float(np.max(abs(np.array(altered["values"])-expect(.5,100000,10.))))
    return {"scope":"actual_forced_DC_passive_comparator_zero_and_timing_current_only","probes":PROBES,
            "rail_v":RAIL,"limit":LIMIT,"rows":rows,"observations":len(rows)*len(PROBES),
            "negative_control":{"control":"wrong_bias_resistor","max_error":err,"refused":err>LIMIT},
            "actual_comparator_qualified":False,"oscillation_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source directory.")
