"""BMC054 four loaded input levels, opposed pan tracks and independent line busses."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice,reference as level_ref,A,LIMIT
# (levels, source resistances, left/right fractions)
PROFILES=(
 ((1.,1.,1.,1.),(0.,0.,0.,0.),((1.,0.),(1.,0.),(0.,1.),(0.,1.))),
 ((.5,.5,.5,.5),(0.,1000.,10000.,33000.),((.5,.5),)*4),
 ((0.,.15,.65,1.),(10000.,4700.,0.,330.),((.1,.9),(.2,.8),(.75,.25),(.8,.2))),
 ((1.,.8,.3,.4),(2200.,1800.,33000.,0.),((.49,.52),(.1,.88),(.8,.24),(.5,.5))),
 ((.25,1.,0.,.9),(0.,10000.,0.,1000.),((0.,1.),(1.,0.),(.9,.1),(.2,.8))),
)
DRIVES=((0.,0.,0.,0.),(1.,-2.,.75,3.),(-5.,5.,-2.,1.),(1.,1.,1.,1.))
LOADS=((10000.,10000.),(2200.,100000.),(100000.,2200.))
PROBES=tuple(f"channel{i}"for i in range(1,5))+("LBUSS","RBUSS","mixL","mixR","LO","RO")

def reference(profile,drive,loads):
    levels,rs,pans=profile;channels=[level_ref(f,r,v)[2]for f,r,v in zip(levels,rs,drive)]
    buses=[];outs=[]
    for side in range(2):
        rsums=[100000+100000*p[side]*(1-p[side]) for p in pans]
        num=sum(ch*p[side]/r for ch,p,r in zip(channels,pans,rsums))
        den=sum(1/r for r in rsums)+(A+1)/100000
        bus=num/den;buses.append(bus);outs.append(-A*bus)
    line=[v*l/(1000+l)for v,l in zip(outs,loads)]
    return [*channels,*buses,*outs,*line]

def deck(profile,drive,loads,reverse_wrong=False):
    levels,rs,pans=profile;lines=["BMC054 visible four-input two-bus finite ideal line mix"]
    for i,(f,r,v,pan)in enumerate(zip(levels,rs,drive,pans),1):
        n=f"channel{i}"
        lines += [f"Vdrive{i} src{i} 0 {v}",segment(f"src{i}",f"src{i}",f"pad{i}",r),
                  segment(f"levtop{i}",f"pad{i}",f"lev{i}",100000*(1-f)),segment(f"levbot{i}",f"lev{i}","0",100000*f),
                  f"Rin{i} lev{i} minus{i} 100k",f"Rfb{i} {n} minus{i} 100k",
                  f"Gamp{i} 0 int{i} 0 minus{i} 1",f"Ramp{i} int{i} 0 1e9",f"Ebuffer{i} {n} 0 int{i} 0 1"]
        for side,p in zip(("L","R"),pan if not reverse_wrong else (pan[0],pan[0])):
            w=f"pan{side}{i}";lines += [segment(f"p{side}top{i}",n,w,100000*(1-p)),
                segment(f"p{side}bottom{i}",w,"0",100000*p),f"Rmix{side}{i} {w} {side}BUSS 100k"]
    for side,l in zip(("L","R"),loads):
        lines += [f"Rfb{side} mix{side} {side}BUSS 100k",f"Gamp{side} 0 int{side} 0 {side}BUSS 1",
                  f"Ramp{side} int{side} 0 1e9",f"Ebuffer{side} mix{side} 0 int{side} 0 1",f"Rline{side} mix{side} {side}O 1k",
                  f"Rload{side} {side}O 0 {l}"]
    return lines+[".op",".end"]

def measure():
    rows=[]
    for profile,drive,loads in itertools.product(PROFILES,DRIVES,LOADS):
        want=reference(profile,drive,loads);got=spice(deck(profile,drive,loads),PROBES);err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"profile":profile,"drive_v":drive,"line_loads_ohm":loads,"expected":want,"actual":got,"max_error_v":err,"pass":err<=LIMIT})
    profile=PROFILES[0];mut=spice(deck(profile,DRIVES[1],LOADS[0],True),PROBES)
    err=max(abs(a-b)for a,b in zip(mut,reference(profile,DRIVES[1],LOADS[0])))
    return {"scope":"BMC054_four_input_loaded_finite_ideal_line_mix_no_headphone_or_external_bus_connections",
            "rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v":LIMIT,"observation_count":len(rows)*len(PROBES),
            "wrong_same_direction_error_v":err,"external_bus_pads_imposed_unconnected":True,
            "right_HVOL_and_physical_TL074_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
