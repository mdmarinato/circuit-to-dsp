"""Literal visible BMC054 roles with right headphone volume contacts unresolved."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_intake import pinned
R=tuple((f"{kind}{i}",100000,a,b)for i in range(1,5)for kind,a,b in (
    ("gain_input",f"lev{i}_w",f"minus{i}"),("gain_feedback",f"channel{i}",f"minus{i}"),
    ("pan_left",f"pan{i}_L_w","LBUSS"),("pan_right",f"pan{i}_R_w","RBUSS")))+tuple(
    (f"{kind}_{side}",value,a,b)for side in ("L","R")for kind,value,a,b in (
    ("mix_feedback",100000,f"mix{side}",f"{side}BUSS"),
    ("line_series",1000,f"mix{side}",f"{side}O"),("volume_series",1000,f"mix{side}",f"hvol{side}_feed"),
    ("headphone_series",10,f"buf{side}",f"cap{side}_positive")))+(
    ("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
C=tuple((f"cap{side}{i}",47e-6,plus,minus)for side in ("L","R")for i,plus,minus in (
    (1,f"cap{side}_positive",f"cap{side}_middle"),(2,f"H{side}",f"cap{side}_middle")))+(
    ("positive_bulk",10e-6,"vp","gnd"),("negative_bulk",10e-6,"gnd","vn"),
    *((f"bypass{j}_{side}",1e-8,rail,"gnd")for j in (1,2)for side,rail in (("P","vp"),("N","vn"))))
POTS={**{f"LEV{i}":{"kind":"A100K","1":f"IN{i}","2":f"lev{i}_w","3":"gnd"}for i in range(1,5)},
      **{f"PAN{i}/1":{"kind":"B100K","1":"gnd","2":f"pan{i}_L_w","3":f"channel{i}"}for i in range(1,5)},
      **{f"PAN{i}/2":{"kind":"B100K","1":f"channel{i}","2":f"pan{i}_R_w","3":"gnd"}for i in range(1,5)},
      "HVOL/1":{"kind":"B100K","1":"gnd","2":"hvolL_w","3":"hvolL_feed"},
      "HVOL/2":{"kind":"B100K","1":None,"2":"hvolR_w","3":None}}
IC1={"1":"channel1","2":"minus1","3":"gnd","4":"vp","5":"gnd","6":"minus2","7":"channel2",
     "8":"channel3","9":"minus3","10":"gnd","11":"vn","12":"gnd","13":"minus4","14":"channel4"}
IC2={"1":"mixL","2":"LBUSS","3":"gnd","4":"vp","5":"hvolL_w","6":"bufL","7":"bufL",
     "8":"bufR","9":"bufR","10":"hvolR_w","11":"vn","12":"gnd","13":"RBUSS","14":"mixR"}
X1={str(i):"ext_vn" if i<=2 else "ext_vp" if i>=9 else "gnd" for i in range(1,11)}
J1={"1":"ext_vp","2":"gnd","3":"gnd","4":"ext_vn"}
PADS={**{f"IN{i}":f"IN{i}"for i in range(1,5)},**{x:x for x in ("LBUSS","RBUSS","LO","RO","HL","HR")},"0V":"gnd"}

def verify(res,caps,pots,ic1,ic2,x1,j1,pads):
    for a,b in zip((res,caps,pots,ic1,ic2,x1,j1,pads),(R,C,POTS,IC1,IC2,X1,J1,PADS)):
        if a!=b:raise ValueError("Literal visible reviewed role changed")
    return 2*(len(res)+len(caps))+3*len(pots)+len(ic1)+len(ic2)+len(x1)+len(j1)+len(pads)

def measure(directory):
    d=pinned(directory)
    total=verify(R,C,POTS,IC1,IC2,X1,J1,PADS)
    return {"scope":"BMC054_literal_visible_logical_role_inventory_partial_right_HVOL",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,
            "capacitors_polarity_plus_minus_or_unpolarized_node_pair":C,"pots":POTS,"IC1_TL074_pins":IC1,"IC2_TL074_pins":IC2,
            "X1_roles":X1,"J1_roles":J1,"wirepads":PADS,"logical_terminal_incidences":total,
            "unresolved_pot_contacts":["HVOL/2.1","HVOL/2.3"],"assigned_logical_terminal_incidences":total-2,
            "resistor_population":dict(Counter(q[1]for q in R)),"capacitor_population":dict(Counter(q[1]for q in C)),
            "right_HVOL_feed_mapping_qualified":False,"actual_board_remap_and_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
