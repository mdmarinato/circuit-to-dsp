"""Conditional closed sample path, separate drawing/prose tap alternatives."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc050_sample_tap_dc import TAPS,A
RON=(470.,1050.,1300.)
SLEW=(0.,100000.,1000000.)
LOADS=((None,None),(10000.,10000.),(100000.,22000.))
FREQS=(.1,1,10,100,1000,5000,10000,20000,40000)
CAP=.22e-6
LIMIT=1e-7
PROBES=("D","tap","store","S")
def conductance(r):return 0 if r is None else 1/r
def reference(pos,ron,slew,loads,f):
    dload,sload=loads
    zc=1/(2j*math.pi*f*CAP);zpath=ron+slew+zc
    b=A/(A+1)
    if pos==TAPS[1]:
        direct=b/(1+1000*(conductance(dload)+1/zpath));tap=direct
    else:
        direct=b/(1+1000*conductance(dload));tap=b
    store=tap*zc/zpath
    out=store*A/(A+1)/(1+1000*conductance(sload))
    return [direct,tap,store,out]
def deck(pos,ron,slew,loads):
    dload,sload=loads;tap="D"if pos==TAPS[1]else"buf"
    lines=[".netlist","Vw vw 0 AC 1",f"Ebuf buf 0 vw buf {A}","Rd buf D 1k",
           f"Etap tap 0 {tap} 0 1",f"Rclosed {tap} middle {ron}",
           segment("slew","middle","store",slew),"Cstore store 0 .22u",f"Eout out 0 store out {A}","Rs out S 1k"]
    if dload is not None:lines.append(f"Rdirect D 0 {dload}")
    if sload is not None:lines.append(f"Rsample S 0 {sload}")
    return "\n".join(lines+[".end",""])
def measure():
    cases=list(itertools.product(TAPS,RON,SLEW,LOADS))
    responses=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,c in enumerate(cases):
        pos,ron,slew,loads=c
        for f,got in zip(FREQS,responses[str(i)]):
            want=reference(*c,f);err=max(abs(a-b)for a,b in zip(want,got))
            rows.append({"tap_hypothesis":pos,"imposed_constant_switch_ohm":ron,"slew_track_ohm":slew,"output_loads_ohm":loads,
                         "frequency_hz":f,"expected":[[q.real,q.imag]for q in want],"actual":[[q.real,q.imag]for q in got],
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC050_imposed_closed_switch_constant_candidate_Ron_two_tap_hypotheses",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_per_v":LIMIT,
            "actual_Ron_is_voltage_temperature_dependent_and_unqualified":True,
            "actual_sample_tap":None,"actual_TL072_switch_and_calibration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
