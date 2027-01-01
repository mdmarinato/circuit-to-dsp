"""Original two input coupling capacitors and four imposed bypass states."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
from scripts.check_bmc054_level_dc import spice
A=1e9
MASKS=tuple(itertools.product((False,True),repeat=2))
SOURCES=((0.,0.),(4700.,33000.))
DRIVES=((1.,0.),(0.,1.),(.7,-.3))
FREQS=(5,10,20,50,100,1000,5000,10000,20000)
PROBES=("AB","MB","audiobuf","modbuf")
LIMIT=1e-7

def reference(mask,rs,drive,f):
    nodes=[]
    for switch,r,v in zip(mask,rs,drive):
        if switch:z=r+100000
        elif f==0:nodes.append(0.);continue
        else:z=r+100000+1/(2j*math.pi*f*1e-7)
        nodes.append(v*100000/z)
    return [*nodes,*[v*A/(A+1) for v in nodes]]
def deck(mask,rs,drive,ac):
    lines=["BMC053 original two coupling paths"]
    for i,(switch,r,v,out,buf)in enumerate(zip(mask,rs,drive,("AB","MB"),("audiobuf","modbuf")),1):
        source=f"Vdrive{i} src{i} 0 "+(f"DC 0 AC {abs(v)} {180 if v<0 else 0}"if ac else str(v))
        lines += [source,segment(f"source{i}",f"src{i}",f"left{i}",r),f"Ccouple{i} left{i} {out} .1u"]
        if switch:lines.append(f"Vbypass{i} left{i} {out} 0")
        lines += [f"Rreturn{i} {out} 0 100k",f"Gamp{i} 0 internal{i} {out} {buf} 1",f"Ramp{i} internal{i} 0 1e9",
                  f"Eb{i} {buf} 0 internal{i} 0 1"]
    return "\n".join([".netlist",*lines[1:],".end",""])if ac else [*lines,".op",".end"]
def measure():
    cases=list(itertools.product(MASKS,SOURCES,DRIVES))
    got=ac_responses({str(i):deck(*c,True)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    ac=[];dc=[]
    for i,c in enumerate(cases):
        mask,rs,d=c
        for f,a in zip(FREQS,got[str(i)]):
            w=reference(*c,f);err=max(abs(x-y)for x,y in zip(a,w))
            ac.append({"switches_closed":mask,"source_ohm":rs,"drive":d,"frequency_hz":f,"expected":[[q.real,q.imag]for q in w],
                       "actual":[[q.real,q.imag]for q in a],"max_error_v_per_v":err,"pass":err<=LIMIT})
        w=reference(*c,0);a=spice(deck(*c,False),PROBES);err=max(abs(x-y)for x,y in zip(a,w))
        dc.append({"switches_closed":mask,"source_ohm":rs,"drive":d,"expected":w,"actual":a,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC053_common_visible_input_capacitor_bypass_states_finite_ideal_no_actual_switch_contact",
            "ac_rows":ac,"dc_rows":dc,"ac_passes":sum(q["pass"]for q in ac),"dc_passes":sum(q["pass"]for q in dc),
            "limit_v_or_v_per_v":LIMIT,"actual_switch_orientation_TL072_and_transients_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
