"""Literal BMC059 visible roles, not physical TL074 package assignment."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc059_intake import pinned
GROUPS={"3MX":(0,6),"5MX":(0,2,4,6),"8MX":tuple(range(7))}
R=(("input_pull",100000,"IN1","gnd"),
   *tuple((f"{kind}_{lane}",value,a,b)for lane,rail in (("lo","vn"),("hi","vp"))for kind,value,a,b in (
       ("manual_feed",68000,rail,f"{lane}_manual_end"),("manual_sum",100000,f"{lane}_manual_w",f"{lane}_sum"),
       ("cv_sum",100000,f"{lane}_cv_w",f"{lane}_sum"),("feedback",100000,f"{lane}_sum",f"{lane}_drive"),
       ("outer_threshold",1000,f"{lane}_drive",f"threshold_{0 if lane=='lo'else 6}"))),
   *tuple((f"ladder_{j}",100000,"lo_drive"if j==0 else f"threshold_{j}","hi_drive"if j==5 else f"threshold_{j+1}")for j in range(6)),
   *tuple((f"mix_{name}_{j}",value,f"compare_{j}",f"{name}_sum")for name,value in (("3MX",200000),("5MX",470000),("8MX",750000))for j in GROUPS[name]),
   *tuple((f"{kind}_{name}",value,a,b)for name in GROUPS for kind,value,a,b in (
       ("mix_feedback",47000,f"{name}_sum",f"{name}_drive"),("mix_series",1000,f"{name}_drive",name))),
   ("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
C=(("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"),
   *tuple((f"bypass{i}_{side}",None,rail,"gnd")for i in range(3)for side,rail in (("p","vp"),("n","vn"))))
POTS={"LOCV":{"1":"gnd","2":"lo_cv_w","3":"LO"},"PWMLO":{"1":"gnd","2":"lo_manual_w","3":"lo_manual_end"},
      "HICV":{"1":"gnd","2":"hi_cv_w","3":"HI"},"PWMHI":{"1":"hi_manual_end","2":"hi_manual_w","3":"gnd"}}
PIN_TRIPLES=((3,2,1),(12,13,14),(10,9,8),(3,2,1),(5,6,7),(10,9,8),(5,6,7))
SECTIONS={f"compare_{i}":{str(a):"IN1",str(b):f"threshold_{i}",str(c):f"compare_{i}"}for i,(a,b,c)in enumerate(PIN_TRIPLES)}
for name,triplet in (("lo",(12,13,14)),("hi",(10,9,8)),("3MX",(3,2,1)),("5MX",(5,6,7)),("8MX",(12,13,14))):
    a,b,c=triplet;SECTIONS[f"sum_{name}"]={str(a):"gnd",str(b):f"{name}_sum",str(c):f"{name}_drive"}
X1={str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)}
J1={"top":"ext_vp","middle_upper":"gnd","middle_lower":"gnd","bottom":"ext_vn"}
PADS={name:name for name in ("IN1","HI","LO","3MX","5MX","8MX")}|{"GND":"gnd"}
def measure(directory):
    d=pinned(directory)
    count=2*(len(R)+len(C))+3*(len(POTS)+len(SECTIONS))+6+len(X1)+len(J1)+len(PADS)
    return {"scope":"BMC059_literal_visible_roles_not_package_mapping","source_sha256":sha256(d["documentation.pdf"]).hexdigest(),
            "resistors":R,"capacitors_unmarked_bypass_value":C,"resistor_population":dict(Counter(q[1]for q in R)),
            "capacitor_population":{"bulk_10u":2,"unmarked_bypass":6},"pot_roles":POTS,
            "opamp_section_roles":SECTIONS,"visible_opamp_power_contacts":6,"output_comparator_groups":GROUPS,
            "X1_numbered_roles":X1,"MOTM_visible_contact_roles_no_numbered_assignment":J1,"wirepads":PADS,
            "logical_terminal_incidences":count,"actual_package_assignment_and_bypass_value_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
