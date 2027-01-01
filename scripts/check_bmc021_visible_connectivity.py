"""BMC021 first-channel visible logical roles, repeated population and PCB erratum."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned

R=(("input_shunt",100000,"in","gnd"),("sum_input",100000,"ac_in","sum_minus"),
   ("sum_feedback",100000,"sum_out","sum_minus"),("bias_input",200000,"bias_w","sum_minus"),
   ("external_bias_input",200000,"external_bias_w","sum_minus"),
   ("rectifier_input",100000,"sum_out","rect_minus"),("rectifier_feedback",100000,"rect_minus","rect_node"),
   ("combiner_rectifier",100000,"rect_node","combine_minus"),("combiner_direct",200000,"sum_out","combine_minus"),
   ("combiner_feedback",200000,"combine_out","combine_minus"),("output_input",100000,"ac_out","output_minus"),
   ("output_feedback",200000,"output_opamp","output_minus"),("optional_limiter_series",200000,"zener_b","output_opamp"),
   ("output_series",1000,"output_opamp","out"))
C=(("input_coupling",1e-7,"in","ac_in"),("output_coupling",1e-7,"combine_out","ac_out"))
P={"BIAS1":{"1":"vn","2":"bias_w","3":"vp"},"XBIAS1":{"1":"gnd","2":"external_bias_w","3":"bias_in"}}
# Diode anode/cathode roles read from the author drawing; names are review keys.
D=(("rectifier_shunt","1N4148","rect_minus","rect_opamp"),
   ("rectifier_series","1N4148","rect_opamp","rect_node"),
   ("optional_zener_a","1N4733","output_minus","zener_common"),
   ("optional_zener_b","1N4733","zener_b","zener_common"))
OP={"sum":{"1":"sum_out","2":"sum_minus","3":"gnd"},
    "rectifier":{"5":"gnd","6":"rect_minus","7":"rect_opamp"},
    "combiner":{"8":"combine_out","9":"combine_minus","10":"gnd"},
    "output":{"12":"gnd","13":"output_minus","14":"output_opamp"}}
HEADER={f"X1-{i}":("external_vn"if i<=2 else "external_vp"if i>=9 else "gnd")for i in range(1,11)}
POWER_R=(("positive_filter",10,"external_vp","vp"),("negative_filter",10,"external_vn","vn"))
POWER_C=(("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True),
         *tuple((f"positive_bypass_{i}",.01e-6,"vp","gnd",False)for i in (1,2)),
         *tuple((f"negative_bypass_{i}",.01e-6,"vn","gnd",False)for i in (1,2)))
def verify(res,cap,pot,diodes,op,header):
    if any(a!=b for a,b in ((res,R),(cap,C),(pot,P),(diodes,D),(op,OP),(header,HEADER))):
        raise ValueError("Visible logical source review differs")
    r=Counter(x[1] for x in res);r=Counter({k:2*v for k,v in r.items()});r.update(x[1]for x in POWER_R)
    c=Counter(x[1]for x in cap);c=Counter({k:2*v for k,v in c.items()});c.update(x[1]for x in POWER_C)
    if r!=Counter({10:2,1000:2,100000:14,200000:12}) or c!=Counter({1e-7:4,.01e-6:4,10e-6:2}):
        raise ValueError("Visible repeated population differs from original BOM")
    if {int(p)for u in op.values()for p in u}!={1,2,3,5,6,7,8,9,10,12,13,14}:raise ValueError("Visible first-channel signal pin group differs")
    return 2*(2*len(res)+2*len(cap)+3*len(pot)+2*len(diodes)+14)+2*len(POWER_R)+2*len(POWER_C)

def measure(directory):
    d=pinned(directory)
    text=subprocess.check_output(["pdftotext","-f","5","-l","6","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True)
    flat=" ".join(text.split())
    for p in ("10 ohm 2","1K ohm 2","100K ohm 14","200K ohm 12","100K Linear Pot 4","TL074 2","1N4148 4","1n4733 4",
              "Power Connecter 1","The -V and +V labels were accidentally reversed"):
        if p not in flat:raise ValueError("Original BOM or erratum absent")
    incidences=verify(R,C,P,D,OP,HEADER)
    return {"scope":"BMC021_first_channel_logical_terminal_roles_and_repeated_BOM_not_native_graph",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"schematic_page":4,
            "visible_first_channel_resistors":R,"visible_first_channel_caps":C,"visible_first_channel_pots":P,
            "visible_first_channel_diode_anode_cathode":D,"visible_first_channel_opamp_pin_roles":OP,
            "author_repeated_channel_count":2,"second_channel_native_reference_designators_verified":False,
            "TL074_power_pin_roles":{"4":"vp","11":"vn"},"power_resistors":POWER_R,"power_caps":POWER_C,
            "visible_eurorack_header_contact_roles":HEADER,"MOTM_drawing_functional_order":["external_vp","gnd","gnd","external_vn"],
            "logical_terminal_incidences_without_connector":incidences,
            "logical_incidence_including_eurorack":incidences+10,"logical_incidence_including_MOTM":incidences+4,
            "BOM_selected_power_connector_count":1,"author_optional_limiter":True,"picture_specific_MOTM_silkscreen_warning":True,
            "actual_board_revision_or_physical_continuity_verified":False,"review_keys_not_native_designators":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
