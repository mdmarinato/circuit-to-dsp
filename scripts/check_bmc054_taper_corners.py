"""Conditional candidate midpoint tolerance corners under drawn loads."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
from scripts.check_super_vcas_slider_cv import segment
PRIOR=ROOT/"database/source-revision-audits/bmc054-pot-documents-925.json"
PRIOR_SHA="f313b1c442f38e2bc57273689dc5c273be8b560b42b8a73bc23cb4072bc01b08"
TRACKS=(80000.,100000.,120000.)
A_FRACTIONS=(.75,.825,.9)
B_FRACTIONS=(.4,.5,.6)
RS=(0.,10000.)
def level_ref(f,total,source):
    lower=f*total;upper=total-lower;rin=100000+100000/(A+1)
    z=lower*rin/(lower+rin)
    w=z/(source+upper+z)
    return w,-A/(A+2)*w
def level_deck(f,total,source):
    return ["BMC054 conditional candidate A midpoint","Vdrive src 0 1",segment("source","src","pad",source),
            segment("upper","pad","wiper",(1-f)*total),segment("lower","wiper","0",f*total),
            "Rin wiper minus 100k","Rfb out minus 100k","Gamp 0 internal 0 minus 1","Ramp internal 0 1e9",
            "Ebuf out 0 internal 0 1",".op",".end"]
def pan_ref(f,r):
    return f/(1+r*f*(1-f)/100000)
def pan_deck(f1,f2,r1,r2):
    lines=["BMC054 candidate B center independent tracks","Vdrive src 0 1","Vleft LBUSS 0 0","Vright RBUSS 0 0"]
    for side,f,r in (("L",f1,r1),("R",f2,r2)):
        lines += [segment("top"+side,"src","w"+side,(1-f)*r),segment("bot"+side,"w"+side,"0",f*r),
                  f"Rmix{side} w{side} {side}BUSS 100k"]
    return lines+[".op",".end"]
def measure():
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Candidate document receipt changed")
    level=[];pan=[]
    for f,r,rs in itertools.product(A_FRACTIONS,TRACKS,RS):
        want=level_ref(f,r,rs);got=spice(level_deck(f,r,rs),("wiper","out"));err=max(abs(x-y)for x,y in zip(got,want))
        level.append({"conditional_fraction_from_ground":f,"track_ohm":r,"source_ohm":rs,"expected":want,"actual":got,"max_error_v":err,"pass":err<=LIMIT})
    for f1,f2,r1,r2 in itertools.product(B_FRACTIONS,B_FRACTIONS,TRACKS,TRACKS):
        want=[pan_ref(f1,r1),pan_ref(f2,r2)];got=spice(pan_deck(f1,f2,r1,r2),("wL","wR"));err=max(abs(x-y)for x,y in zip(got,want))
        pan.append({"independent_left_right_fractions":[f1,f2],"track_ohm":[r1,r2],"expected":want,"actual":got,"sum_gain":sum(got),"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC054_candidate_document_midpoint_track_tolerance_independent_conditional_corners",
            "pot_document_receipt_sha256":PRIOR_SHA,"level_rows":level,"pan_rows":pan,"level_passes":sum(q["pass"]for q in level),
            "pan_passes":sum(q["pass"]for q in pan),"limit_v":LIMIT,
            "level_wiper_range":[min(q["actual"][0]for q in level),max(q["actual"][0]for q in level)],
            "pan_sum_range":[min(q["sum_gain"]for q in pan),max(q["sum_gain"]for q in pan)],
            "joint_mechanical_tracking_distribution_qualified":False,"actual_part_taper_and_board_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
