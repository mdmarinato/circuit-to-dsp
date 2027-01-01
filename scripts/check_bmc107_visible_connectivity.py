"""Visible BMC107 connectivity, diode orientations and explicit raw logic taps."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_intake import pinned
R={};D={};P={};LD={};U={}
def resistor(name,value,a,b):R[name]={"ohm":value,"ends":[a,b]}
def diode(name,a,b):D[name]={"anode":a,"cathode":b}
for i,(p,m,o) in ((1,(5,6,7)),(2,(3,2,1))):
    resistor(f"input_ref{i}",100000,f"IN{i}","gnd")
    resistor(f"threshold_feed{i}",100000,f"threshold_wiper{i}",f"threshold_sum{i}")
    resistor(f"cv_feed{i}",100000,f"cv_wiper{i}",f"threshold_sum{i}")
    P[f"THR{i}"]={"ohm":100000,"label":"B","contacts":{"1":"vn","2":f"threshold_wiper{i}","3":"vp"}}
    P[f"CV{i}"]={"ohm":100000,"label":"B","contacts":{"1":"gnd","2":f"cv_wiper{i}","3":f"V{i}"}}
    U[f"comparator{i}"]={"drawn_label":"TL062P","pins":{str(p):f"IN{i}",str(m):f"threshold_sum{i}",str(o):f"raw{i}"}}
for name,raw,pad,p,m,o,plus,minus in (
    ("BOTH","logic_BOTH","BOTH",5,6,7,"both_pos","gnd"),
    ("1ONLY","logic_1ONLY","1ONLY",10,9,8,"only1_pos","only1_neg"),
    ("2ONLY","logic_2ONLY","2ONLY",12,13,14,"only2_pos","only2_neg"),
    ("NONE","logic_NONE","NONE",3,2,1,"gnd","none_neg")):
    U[name]={"drawn_label":"TL064P","pins":{str(p):plus,str(m):minus,str(o):raw}}
    resistor(f"LED_{name}",10000,raw,f"LED_anode_{name}")
    LD[name]={"anode":f"LED_anode_{name}","cathode":"gnd"}
for raw,pad in (("raw1","O1"),("raw2","O2"),*((f"logic_{x}",x)for x in ("BOTH","1ONLY","2ONLY","NONE"))):
    diode(f"gate_{pad}",raw,f"gate_diode_{pad}")
    resistor(f"gate_series_{pad}",2700,f"gate_diode_{pad}",pad)
    resistor(f"gate_shunt_{pad}",2200,pad,"gnd")
resistor("both_pull",100000,"vp","both_pos")
resistor("none_pull",100000,"none_neg","vn")
for i in (1,2):
    diode(f"both_gate{i}","both_pos",f"raw{i}")
    diode(f"none_gate{i}",f"raw{i}","none_neg")
    diode(f"only{i}_on",f"raw{i}",f"only{i}_on_diode")
    resistor(f"only{i}_on_feed",100000,f"only{i}_on_diode",f"only{i}_pos")
    resistor(f"only{i}_on_shunt",100000,f"only{i}_pos","gnd")
    diode(f"only{i}_off",f"raw{3-i}",f"only{i}_neg")
    resistor(f"only{i}_neg_pull",100000,"vp",f"only{i}_neg")
    resistor(f"only{i}_neg_shunt",10000,f"only{i}_neg","gnd")
C={}
for side,rail,external in (("positive","vp","ext_vp"),("negative","vn","ext_vn")):
    resistor(f"{side}_filter",10,external,rail)
    C[f"{side}_bulk"]={"farad":1e-5,"ends":[rail,"gnd"]if side=="positive"else["gnd",rail],"polarity_order":"positive,negative"}
    for i in (1,2):C[f"{side}_bypass{i}"]={"farad":1e-8,"ends":[rail,"gnd"]}
POWER={"quad":{"4":"vp","11":"vn"},"dual":{"8":"vp","4":"vn"}}
PADS=["IN1","IN2","V1","V2","O1","O2","BOTH","1ONLY","2ONLY","NONE","0V"]
CONNECTORS={"X1":{str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)},
            "J1_rows_top_to_bottom":["ext_vp","gnd","gnd","ext_vn"]}
def measure(directory):
    pinned(directory)
    total=2*(len(R)+len(D)+len(LD)+len(C))+3*(len(P)+len(U))+sum(map(len,POWER.values()))+len(PADS)+10+4
    return {"scope":"BMC107_visible_two_raw_comparators_and_four_logic_stages_not_physical_pinout",
        "resistors":R,"diodes":D,"LEDs":LD,"pot_tracks":P,"opamp_sections":U,"capacitors":C,
        "power_pin_roles":POWER,"wirepads":PADS,"connectors":CONNECTORS,
        "CV_normals_by_author_prose":{"V1":"gnd","V2":"gnd"},"logic_uses_raw_pre_output_divider":True,
        "logical_terminal_incidences":total,"resistor_population":dict(Counter(q["ohm"]for q in R.values())),
        "actual_numbered_jack_and_device_identity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
