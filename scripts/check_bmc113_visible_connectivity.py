"""Literal six outputs, spare amplifier and symbolic input jack normals."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc113_intake import pinned
R={};D={};U={};C={}
def resistor(name,value,a,b):R[name]={"ohm":value,"ends":[a,b]}
def diode(name,a,b):D[name]={"anode":a,"cathode":b}
for role,pins,net in (("high_a",(10,9,8),"INA"),("high_b",(12,13,14),"INB"),
    ("low_a",(3,2,1),"INA"),("low_b",(5,6,7),"INB")):
    branch=role.split("_")[0]
    U[role]={"drawn_package_group":"selector_quad","pins":{str(pins[0]):net,str(pins[1]):branch,str(pins[2]):role}}
    diode(role,role if branch=="high"else branch,branch if branch=="high"else role)
resistor("high_pull",100000,"high","vn");resistor("low_pull",100000,"low","vp")
for name,value,a,b in (
    ("sum_in_a",100000,"INA","sum_minus"),("sum_in_b",100000,"INB","sum_minus"),("sum_fb",100000,"negative_sum","sum_minus"),
    ("positive_in",100000,"negative_sum","positive_minus"),("positive_fb",100000,"positive_sum","positive_minus"),
    ("diff_a",100000,"INA","diff_plus"),("diff_plus_ground",100000,"diff_plus","gnd"),
    ("diff_b",100000,"INB","diff_minus"),("diff_fb",100000,"difference","diff_minus"),
    ("rect_input",100000,"difference","rect_minus"),("rect_fb",100000,"half","rect_minus"),
    ("abs_half_feed",100000,"half","abs_minus"),("abs_direct_feed",200000,"difference","abs_minus"),
    ("abs_fb",100000,"absolute","abs_minus")):
    resistor(name,value,a,b)
diode("rect_feedback_clamp","rect_raw","rect_minus")
diode("rect_half","half","rect_raw")
for role,group,pins,nets in (
    ("negative_sum","arithmetic_quad",(3,2,1),("gnd","sum_minus","negative_sum")),
    ("difference","arithmetic_quad",(5,6,7),("diff_plus","diff_minus","difference")),
    ("rect","arithmetic_quad",(10,9,8),("gnd","rect_minus","rect_raw")),
    ("positive_sum","arithmetic_quad",(12,13,14),("gnd","positive_minus","positive_sum")),
    ("absolute","output_dual",(3,2,1),("gnd","abs_minus","absolute")),
    ("spare","output_dual",(5,6,7),("gnd","spare_out","spare_out"))):
    U[role]={"drawn_package_group":group,"pins":{str(p):n for p,n in zip(pins,nets)}}
J={}
for pad,net in (("HIGH","high"),("LOW","low"),("-SUM","negative_sum"),("+SUM","positive_sum"),("A-B","difference"),("ABS_DIF","absolute")):
    resistor(f"series_{pad}",1000,net,pad)
    J[pad]={"tip":pad,"sleeve":"gnd","switch_symbol":None}
for name in ("INA","INB"):J[name]={"tip":name,"sleeve":"gnd","switch_symbol":"gnd"}
for side,rail,external in (("positive","vp","ext_vp"),("negative","vn","ext_vn")):
    resistor(f"{side}_filter",10,external,rail)
    C[f"{side}_bulk"]={"farad":1e-5,"positive_negative":[rail,"gnd"]if side=="positive"else["gnd",rail]}
    for i in range(3):C[f"{side}_bypass{i}"]={"farad":1e-8,"ends":[rail,"gnd"]}
POWER=[{"4":"vp","11":"vn"},{"4":"vp","11":"vn"},{"8":"vp","4":"vn"}]
CONNECTORS={"10_visible_rows_top_to_bottom":["ext_vp"]*2+["gnd"]*6+["ext_vn"]*2,
    "J1_visible_rows_top_to_bottom":["ext_vp","gnd","gnd","ext_vn"]}
def measure(directory):
    pinned(directory)
    count=2*(len(R)+len(D)+len(C))+3*(len(U)+len(J))+sum(map(len,POWER))+14
    return {"scope":"BMC113_visible_all_six_output_roles_and_spare_not_physical_package_assignment",
        "resistors":R,"capacitors":C,"diodes":D,"opamp_sections":U,"jack_symbol_roles":J,
        "power_pin_roles":POWER,"connector_visible_rows":CONNECTORS,"logical_terminal_incidences":count,
        "resistor_population":dict(Counter(q["ohm"]for q in R.values())),
        "actual_numbered_jacks_package_and_PCB_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
