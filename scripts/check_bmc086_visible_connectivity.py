"""Visual population review with explicit unknown TL074 package membership."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc086_intake import pinned

PRIOR="4f11506ba58650e5cc2d24495f6e225f37e411168e491d0b3d285033238e8fea"
# Review names, not source PCB reference designators.
RES=(
 ("entry",470000,"ain","entry_minus"),
 ("resonance_return",470000,"res_wiper","entry_minus"),
 ("entry_feedback",100000,"entry_raw","entry_minus"),
 ("output_input",100000,"out_coupled","out_minus"),
 ("output_feedback",470000,"output_raw","out_minus"),
 ("output_series",1000,"output_raw","out"),
 ("cv_mix",100000,"cv_wiper","cutoff_minus"),
 ("freq_mix",100000,"freq_wiper","cutoff_minus"),
 ("cutoff_feedback",22000,"cutoff_lower","cutoff_minus"),
 ("control_invert_input",100000,"cutoff_lower","control_minus"),
 ("control_invert_feedback",100000,"cutoff_upper","control_minus"),
 ("positive_filter",10,"external_vp","vp"),
 ("negative_filter",10,"external_vn","vn"),
)
CAPS=(
 ("entry_feedback",100e-12,"entry_raw","entry_minus",False),
 *tuple((f"stage{i}",.047e-6,"entry_raw"if i==1 else f"buffer{i-1}",f"tap{i}",False)for i in range(1,5)),
 ("output_coupling",10e-6,"buffer4","out_coupled",True),
 ("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True),
 *tuple((f"positive_bypass{i}",.01e-6,"vp","gnd",False)for i in (1,2)),
 *tuple((f"negative_bypass{i}",.01e-6,"vn","gnd",False)for i in (1,2)),
)
# Visible individual unit pin numbers; package membership deliberately absent.
UNITS={
 "entry":{"10":"gnd","9":"entry_minus","8":"entry_raw"},
 "buffer1":{"3":"tap1","2":"buffer1","1":"buffer1"},
 "buffer2":{"5":"tap2","6":"buffer2","7":"buffer2"},
 "buffer3":{"10":"tap3","9":"buffer3","8":"buffer3"},
 "buffer4":{"12":"tap4","13":"buffer4","14":"buffer4"},
 "output":{"5":"gnd","6":"out_minus","7":"output_raw"},
 "cutoff":{"3":"gnd","2":"cutoff_minus","1":"cutoff_lower"},
 "control_invert":{"12":"gnd","13":"control_minus","14":"cutoff_upper"},
}
POTS={
 "RES":{"type":"C100K","pins":{"1":"gnd","2":"res_wiper","3":"output_raw"}},
 "FCV":{"type":"B100K","pins":{"1":"gnd","2":"cv_wiper","3":"cvin"}},
 "FREQ":{"type":"B100K","pins":{"1":"gnd","2":"freq_wiper","3":"vp"}},
}
DIODES=[]
for c in range(1,5):
    path=["cutoff_upper",f"d{c}_1",f"d{c}_2",f"d{c}_3",f"tap{c}",
          f"d{c}_5",f"d{c}_6",f"d{c}_7","cutoff_lower"]
    DIODES.extend((f"column{c}_diode{j}",a,b)for j,(a,b)in enumerate(zip(path,path[1:]),1))
DIODES=tuple(DIODES)
BOM_RES={10:2,1000:1,22000:1,100000:6,470000:3}
BOM_CAP={.01e-6:4,100e-12:1,.047e-6:4,10e-6:3}
# Diagram shows ten unlabeled Eurorack pads and a four-contact alternative.
HEADER=["external_vp"]*2+["gnd"]*6+["external_vn"]*2
ALTERNATE=["external_vp","gnd","gnd","external_vn"]


def verify_inventory(res,caps,units,pots,diodes,header):
    if Counter(r[1]for r in res)!=BOM_RES or Counter(c[1]for c in caps)!=BOM_CAP or len(diodes)!=32:
        raise ValueError("Original BOM count differs")
    # Every signal pin appears twice, but the native IC identity is not available.
    if Counter(p for u in units.values()for p in u)!=Counter({str(i):2 for i in range(1,15)if i not in (4,11)}):
        raise ValueError("TL074 signal pin inventory differs")
    for actual,want in ((res,RES),(caps,CAPS),(units,UNITS),(pots,POTS),(diodes,DIODES),(header,HEADER)):
        if actual!=want:raise ValueError("Reviewed endpoint differs")
    return 2*len(res)+2*len(caps)+sum(len(x)for x in units.values())+4+3*len(pots)+2*len(diodes)+len(header)


def measure(directory):
    raw=pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc086-intake-772.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Original intake differs")
    text=subprocess.check_output(["pdftotext","-f","3","-l","4","-layout",str(directory/"documentation.pdf"),"-"],text=True)
    rows=[" ".join(line.split()).lower() for line in text.splitlines()]
    for phrase in ("tl074 2","1n4148 32","10 ohm 2","1k ohm 1","22k ohm 1","100k ohm 6","470k ohm 3",
                   "b100k potentiometer 2","c100k potentiometer 1",".01uf 4","100pf 1",".047uf 4","10uf 3",
                   "power connecter 1","jacks 3"):
        if not any(line==phrase or line.startswith(phrase+" ")for line in rows):
            raise ValueError("Original BOM row missing: "+phrase)
    return {"scope":"BMC086_visual_population_and_contact_review_without_native_package_identity",
            "source_sha256":sha256(raw["documentation.pdf"]).hexdigest(),"intake_sha256":PRIOR,
            "schematic_page":2,"bom_pages":[3,4],"review_keys_are_not_native_designators":True,
            "resistors":RES,"capacitors":CAPS,"signal_units_visible_pins":UNITS,
            "TL074_power_pin_roles_each_package":{"4":"vp","11":"vn"},"actual_package_membership_unknown":True,
            "pots":POTS,"diode_anode_cathode_nodes":DIODES,
            "Eurorack_header_functional_top_to_bottom":HEADER,"MOTM_alternate_functional_top_to_bottom":ALTERNATE,
            "native_header_numbers_not_obtained":True,"external_wirepads":["ain","cvin","out","gnd"],
            "component_counts":{"resistors":len(RES),"caps":len(CAPS),"diodes":len(DIODES),"pots":len(POTS),"TL074_packages":2},
            "reviewed_logical_terminal_incidences_with_Eurorack":verify_inventory(RES,CAPS,UNITS,POTS,DIODES,HEADER),
            "native_PCB_netlist_and_ground_fill_qualified":False,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
