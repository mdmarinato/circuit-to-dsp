"""BMC041 visual BOM and number roles, independent four output paths retained."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_intake import pinned

PRIOR="69d0acc0769208e4796e9b518cc7f34d6f71b55829226167b7891228fedc66c8"
R=(
 ("spread_mix",100000,"spreadw","sum_minus"),("cv_mix",100000,"cvw","sum_minus"),
 ("sum_feedback",100000,"suminv","sum_minus"),("first_inv_in",100000,"suminv","s1_minus"),
 ("first_inv_fb",100000,"s1","s1_minus"),("double_ref",100000,"s2_minus","gnd"),
 ("double_fb",100000,"s2","s2_minus"),("main_shunt",100000,"in","gnd"),
 *tuple((f"plus{i}_{name}",100000,a,b)for i in (1,2)for name,a,b in
        (("main","mainbuf",f"pneg{i}"),("spread",f"s{i}",f"pneg{i}"),("fb",f"pinter{i}",f"pneg{i}"),
         ("invert_in",f"pinter{i}",f"pneg2{i}"),("invert_fb",f"plus{i}",f"pneg2{i}"))),
 *tuple((f"minus{i}_{name}",100000,a,b)for i in (1,2)for name,a,b in
        (("main","mainbuf",f"mpos{i}"),("ref",f"mpos{i}","gnd"),("spread",f"s{i}",f"mneg{i}"),
         ("fb",f"minus{i}",f"mneg{i}"))),
 *tuple((f"series_{name}",1000,name,f"out_{name}")for name in ("plus1","plus2","minus1","minus2")),
 ("positive_filter",10,"external_vp","vp"),("negative_filter",10,"external_vn","vn")
)
CAPS=tuple((f"positive_bypass{i}",.01e-6,"vp","gnd",False)for i in (1,2,3))+tuple(
 (f"negative_bypass{i}",.01e-6,"vn","gnd",False)for i in (1,2,3))+(
 ("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True))
POTS={"SPREAD":{"type":"A100K","pins":{"1":"gnd","2":"spreadw","3":"vp"}},
      "CVATTN":{"type":"A100K","pins":{"1":"gnd","2":"cvw","3":"cvin"}}}
TL074={
 "sum":{"3":"gnd","2":"sum_minus","1":"suminv"},
 "s1":{"5":"gnd","6":"s1_minus","7":"s1"},
 "s2":{"10":"s1","9":"s2_minus","8":"s2"},
 "main":{"12":"in","13":"mainbuf","14":"mainbuf"},
 "plus1_sum":{"3":"gnd","2":"pneg1","1":"pinter1"},
 "plus1_inv":{"5":"gnd","6":"pneg21","7":"plus1"},
 "plus2_sum":{"10":"gnd","9":"pneg2","8":"pinter2"},
 "plus2_inv":{"12":"gnd","13":"pneg22","14":"plus2"},
}
# pneg2 is the plus2 sum, pneg21 and pneg22 are final-inverter nodes.
TL072={"1":"minus1","2":"mneg1","3":"mpos1","4":"vn","5":"mpos2","6":"mneg2","7":"minus2","8":"vp"}
HEADER={f"X1-{i}":("external_vn"if i<=2 else"external_vp"if i>=9 else"gnd")for i in range(1,11)}
BOM_R={10:2,1000:4,100000:26}
BOM_C={.01e-6:6,10e-6:2}


def verify(res,caps,pots,tl074,tl072,header):
    if Counter(x[1]for x in res)!=BOM_R or Counter(x[1]for x in caps)!=BOM_C:
        raise ValueError("Original author population differs")
    if Counter(p for u in tl074.values()for p in u)!=Counter({str(i):2 for i in range(1,15)if i not in (4,11)}):
        raise ValueError("Repeated TL074 pin groups differ")
    for a,b in ((res,R),(caps,CAPS),(pots,POTS),(tl074,TL074),(tl072,TL072),(header,HEADER)):
        if a!=b:raise ValueError("Reviewed connection differs")
    return 2*len(res)+2*len(caps)+3*len(pots)+sum(len(x)for x in tl074.values())+4+len(tl072)+len(header)


def measure(directory):
    raw=pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc041-intake-785.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Source intake differs")
    text=subprocess.check_output(["pdftotext","-f","3","-l","4","-layout",str(directory/"documentation.pdf"),"-"],text=True)
    lines=[" ".join(line.split()).lower()for line in text.splitlines()]
    for phrase in ("tl074 2","tl072 1","10 ohm 2","1k ohm 4","100k ohm 26","a100k ohm pot 2",".01uf 6","10uf 2","jack 6"):
        if not any(l==phrase or l.startswith(phrase+" ")for l in lines):raise ValueError("Original BOM row absent")
    return {"scope":"BMC041_visible_BOM_and_logical_terminal_review",
            "source_sha256":sha256(raw["documentation.pdf"]).hexdigest(),"intake_sha256":PRIOR,
            "schematic_page":3,"resistors":R,"capacitors":CAPS,"pots":POTS,
            "TL074_signal_sections":TL074,"TL074_power_pin_roles_each":{"4":"vp","11":"vn"},
            "TL074_actual_package_membership_unknown":True,"TL072_all_visible_pin_roles":TL072,
            "X1_numbered_contacts":HEADER,"MOTM_alternative_functional_contacts":["external_vp","gnd","gnd","external_vn"],
            "external_wirepads":["in","cvin","out_plus1","out_plus2","out_minus1","out_minus2","gnd"],
            "component_counts":{"resistors":len(R),"capacitors":len(CAPS),"pots":len(POTS),"opamp_packages":3},
            "reviewed_terminal_incidences_with_Eurorack":verify(R,CAPS,POTS,TL074,TL072,HEADER),
            "review_keys_not_native_PCB_designators":True,"actual_jack_and_MOTM_numbering_unknown":True,
            "native_PCB_continuity_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
