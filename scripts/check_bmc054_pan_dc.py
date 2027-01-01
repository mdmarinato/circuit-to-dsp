"""BMC054 oppositely wired loaded dual pan tracks, forced summing nodes."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice,LIMIT
FRACTIONS=tuple((f,1-f)for f in (0.,.05,.1,.25,.5,.75,.9,.95,1.))+((.49,.52),(.1,.88),(.8,.24))
DRIVES=(-5.,.25,5.)
PROBES=("wL","wR","i(vleft)","i(vright)")

def divider(f):
    return f/(1+f*(1-f))
def reference(fractions,v):
    w=[v*divider(f)for f in fractions]
    return [*w,*[q/100000 for q in w]]
def deck(fractions,v,mutant=False):
    lines=["BMC054 loaded opposite pan tracks",f"Vdrive channel 0 {v}","Vleft LBUSS 0 0","Vright RBUSS 0 0"]
    for side,f in zip(("L","R"),fractions if not mutant else (fractions[0],fractions[0])):
        lines += [segment(f"top{side}","channel",f"w{side}",100000*(1-f)),
                  segment(f"bottom{side}",f"w{side}","0",100000*f),f"Rmix{side} w{side} {side}BUSS 100k"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for f,v in itertools.product(FRACTIONS,DRIVES):
        want=reference(f,v);got=spice(deck(f,v),PROBES);err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"imposed_electrical_left_right_fractions":f,"forced_channel_v":v,"expected_wiper_v_and_bus_a":want,
                     "actual_wiper_v_and_bus_a":got,"max_error_v_or_a":err,"pass":err<=LIMIT})
    mutant=spice(deck((.1,.9),5.,True),PROBES);err=max(abs(a-b)for a,b in zip(mutant,reference((.1,.9),5.)))
    return {"scope":"BMC054_loaded_opposed_pan_tracks_conditional_forced_virtual_mix_buses",
            "rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v_or_a":LIMIT,
            "midpoint_each_gain":divider(.5),"midpoint_sum_gain":2*divider(.5),
            "wrong_same_direction_error":err,"actual_dual_track_mechanical_taper_and_board_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
