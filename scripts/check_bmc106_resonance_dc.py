"""Conditional resonance divider and noninverting gain with imposed buffer drive."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-8
FRACTIONS=(0.,.1,.5,.9,1.)
DRIVES=(-2.,0.,2.)
LOADS=(10000.,100000.,1000000.)
PROBES=("low","wiper","resout","minus","out")
def reference(f,v,load):
    low=v*33000/133000
    wiper=v*(33000+100000*f)/133000
    resout=wiper*A/(1+A/2)
    return [low,wiper,resout,resout/2,v*load/(load+1000)]
def deck(f,v,load):
    # Collapse the zero resistance endpoint by aliasing its node, not adding epsilon resistance.
    low="low"
    wiper="low" if f==0 else "buf" if f==1 else "wiper"
    ext=["BMC106 fixed finite gain and forced buffer voltage",f"Vbuf buf 0 {v}","Rlower low 0 33k",
         f"Rout buf out 1k",f"Rload out 0 {load}","Rgf resout minus 10k","Rg minus 0 10k"]
    if f>0:ext.append(f"Rtracklow low {wiper} {100000*f}")
    if f<1:ext.append(f"Rtrackhigh {wiper} buf {100000*(1-f)}")
    ext.extend([f"Gamp 0 internal {wiper} minus 1",f"Rgain internal 0 {A}","Eout resout 0 internal 0 1"])
    return ext+[".op",".end"],("low",wiper,"resout","minus","out")
def measure():
    rows=[]
    for f,v,load in itertools.product(FRACTIONS,DRIVES,LOADS):
        d,p=deck(f,v,load);actual=spice(d,p)
        expected=reference(f,v,load);err=max(abs(a-b)for a,b in zip(actual,expected))
        rows.append({"electrical_fraction_from_contact1":f,"forced_buffer_v":v,"output_load_ohm":load,
            "expected_v":expected,"actual_v":actual,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC106_resonance_dc_forced_buffer_ideal_infinite_input_impedance_finite_gain","gain":A,
        "probes":PROBES,"limit_v":LIMIT,"rows":rows,"passes":sum(q["pass"]for q in rows),
        "ideal_resonance_gain_min":66/133,"ideal_resonance_gain_max":2.,
        "actual_LED_load_and_TL064_output_impedance_qualified":False,"actual_pot_taper_and_tracking_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
