"""Conditional diode branch envelopes at the four logic amplifier inputs."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
RAILS=(12.,15.)
DROPS=(0.,.5,.8)
MAGNITUDES=((.6,.65),(.8,.85),(.9,.95))
PROBES=("both","onep","onen","twop","twon","none")
LIMIT=1e-8
def reference(rail,a,b,d):
    return [min(rail,a+d,b+d),max(0,(a-d)/2),max(rail/11,b-d),
            max(0,(b-d)/2),max(rail/11,a-d),max(-rail,a-d,b-d)]
def decisions(v):return [v[0]>0,v[1]>v[2],v[3]>v[4],0>v[5]]
def deck(rail,a,b,d):
    raw={"a":a,"b":b}
    lines=["BMC107 imposed raw outputs and fixed-drop branch comparison",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",f"Va a 0 {a}",f"Vb b 0 {b}",
        "Rboth vp both 100k","Rnone none vn 100k"]
    low=min(raw,key=raw.get);high=max(raw,key=raw.get)
    if raw[low]+d<rail:lines.append(f"Vboth both {low} {d}")
    if raw[high]-d>-rail:lines.append(f"Vnone {high} none {d}")
    for name,own,other in (("one","a","b"),("two","b","a")):
        lines.extend([f"R{name}pos {name}p 0 100k",f"R{name}negpull vp {name}n 100k",f"R{name}negshunt {name}n 0 10k"])
        if raw[own]>d:
            lines.extend([f"V{name}pd {own} {name}d {d}",f"R{name}feed {name}d {name}p 100k"])
        if raw[other]-d>rail/11:lines.append(f"V{name}nd {other} {name}n {d}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for rail,bits,mag,d in itertools.product(RAILS,itertools.product((False,True),repeat=2),MAGNITUDES,DROPS):
        a,b=[rail*m*(1 if bit else -1)for m,bit in zip(mag,bits)]
        got=spice(deck(rail,a,b,d),PROBES);w=reference(rail,a,b,d);err=max(abs(x-y)for x,y in zip(got,w))
        target=[bits[0]and bits[1],bits[0]and not bits[1],bits[1]and not bits[0],not(bits[0]or bits[1])]
        rows.append({"rail_v":rail,"word":list(bits),"forced_raw_v":[a,b],"imposed_drop_v":d,
            "actual_v":got,"expected_v":w,"expected_decisions":target,"actual_decisions":decisions(got),
            "max_error_v":err,"pass":err<=LIMIT and decisions(got)==target})
    return {"scope":"BMC107_forced_raw_comparator_output_diode_states_not_actual_devices",
        "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
        "equal_voltage_parallel_diode_current_split_qualified":False,"actual_threshold_device_and_timing_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
