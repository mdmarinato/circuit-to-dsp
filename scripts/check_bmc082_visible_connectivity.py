"""Literal four-channel visible roles, not actual numbered jack or package assignment."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc082_intake import pinned
CHANNELS=(1,2,3,4)
R=tuple((f"{role}{i}",val,a,b)for i in CHANNELS for role,val,a,b in (
    ("input_feed",100000,f"coupled{i}",f"rect_minus{i}"),("rect_feedback",100000,f"rect_minus{i}",f"half{i}"),
    ("half_mix",100000,f"half{i}",f"sum_minus{i}"),("dry_mix",200000,f"coupled{i}",f"sum_minus{i}"),
    ("sum_feedback",330000,f"sum_minus{i}",f"rectified{i}"),("output_series",1000,f"output_coupled{i}",f"OUT{i}")))+(
    ("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
CAP=tuple((f"{role}{i}",10e-6,p,n)for i in CHANNELS for role,p,n in (
    ("input_coupling",f"coupled{i}",f"IN{i}"),("output_coupling",f"rectified{i}",f"output_coupled{i}")))+(
    ("positive_bulk",10e-6,"vp","gnd"),("negative_bulk",10e-6,"gnd","vn"))+tuple(
    (f"bypass{j}_{side}",1e-8,rail,"gnd")for j in range(2)for side,rail in (("p","vp"),("n","vn")))
DIODES={f"{role}{i}":{"anode":a,"cathode":b}for i in CHANNELS for role,a,b in (
    ("clamp",f"rect_minus{i}",f"rect_opout{i}"),("half",f"rect_opout{i}",f"half{i}"))}
SECTIONS={}
for i in CHANNELS:
    first=(3,2,1)if i in (1,3)else(12,13,14)
    second=(5,6,7)if i in (1,3)else(10,9,8)
    for role,(p,m,o),minus,out in (("rect",first,f"rect_minus{i}",f"rect_opout{i}"),("sum",second,f"sum_minus{i}",f"rectified{i}")):
        SECTIONS[f"{role}{i}"]={str(p):"gnd",str(m):minus,str(o):out}
JACKS={f"IN{i}":{"tip":f"IN{i}","sleeve":"gnd","normal":None if i==1 else f"OUT{i-1}"}for i in CHANNELS}|{
    f"OUT{i}":{"tip":f"OUT{i}","sleeve":"gnd","normal":None}for i in CHANNELS}
X1={str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)}
def measure(directory):
    d=pinned(directory)
    total=2*(len(R)+len(CAP)+len(DIODES))+3*(len(SECTIONS)+len(JACKS))+4+len(X1)
    return {"scope":"BMC082_literal_four_visible_rectifier_channels_and_normals",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,"capacitor_polarity_or_roles":CAP,
            "diode_symbol_roles":DIODES,"opamp_section_roles":SECTIONS,"visible_opamp_power_roles_count":4,
            "jack_symbol_roles":JACKS,"X1_numbered_roles":X1,"logical_terminal_incidences":total,
            "resistor_population":dict(Counter(q[1]for q in R)),"capacitor_population_drawing":dict(Counter(q[1]for q in CAP)),
            "actual_numbered_jack_pin_mapping_qualified":False,"actual_opamp_package_assignment_qualified":False,
            "actual_coupling_polarity_bias_and_diode_population_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
