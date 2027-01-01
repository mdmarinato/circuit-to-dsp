"""Original BMC050 visible contacts; never assign unresolved tap or unused pins."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc050_intake import pinned
R=(("direct_series",1000,"direct_buf","D"),("sample_series",1000,"sample_buf","S"),
   ("gate_series",1000,"gate_raw","G"),("gate_LED_series",1000,"gate_raw","gate_LED_a"),
   ("trigger_series",1000,"trig_raw","T"),("trigger_LED_series",1000,"trig_raw","trigger_LED_a"),
   ("trigger_RC_return",100000,"trigger_control","gnd"),("sample_control_return",100000,"sample_control","gnd"),
   ("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
C=(("sample_store",.22e-6,"sample_store","gnd"),("trigger_couple",.01e-6,"gate_raw","trigger_control"),
   ("positive_bulk",10e-6,"vp","gnd"),("negative_bulk",10e-6,"gnd","vn"),
   ("positive_bypass",.01e-6,"vp","gnd"),("negative_bypass",.01e-6,"vn","gnd"),
   ("regulator_bypass",.01e-6,"five","gnd"))
POTS={"VOLT":{"1":"gnd","2":"volt_w","3":"five"},"SLEW":{"1":"sample_store","2":"sample_switch_out","3":"sample_switch_out"}}
OPAMP={"1":"direct_buf","2":"direct_buf","3":"volt_w","4":"vn","5":"sample_store","6":"sample_buf","7":"sample_buf","8":"vp"}
SWITCH={"3":"trig_raw","4":"five","5":"trigger_control","6":"sample_control","7":"gnd",
        "8":"direct_buf","9":"sample_switch_out","14":"five"}
REGULATOR={"1":"five","2":"gnd","3":"vp"}
LED={"gate":{"anode":"gate_LED_a","cathode":"gnd"},"trigger":{"anode":"trigger_LED_a","cathode":"gnd"}}
BUTTON={"PS1":"five","PS2":"gate_raw"}
TOGGLE={"top":"gate_raw","center":"sample_control","bottom":"trig_raw"}
X1={str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)}
J1={"visible_pin_1":"ext_vp","second_visible_contact":"gnd","third_visible_contact":"gnd","fourth_visible_contact":"ext_vn"}
PADS={"D":"D","S":"S","G":"G","T":"T","GND":"gnd"}
def measure(directory):
    d=pinned(directory)
    count=sum((2*len(R),2*len(C),3*len(POTS),len(OPAMP),len(SWITCH),len(REGULATOR),2*len(LED),
               len(BUTTON),len(TOGGLE),len(X1),len(J1),len(PADS)))
    return {"scope":"BMC050_literal_visible_drawing_roles_not_installed_board",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,"capacitors":C,
            "pot_numbered_roles":POTS,"TL072_numbered_roles":OPAMP,"CD4066_numbered_roles_drawing":SWITCH,
            "CD4066_unshown_pins":[1,2,10,11,12,13],"regulator_numbered_symbol_roles":REGULATOR,
            "LED_roles":LED,"button_roles":BUTTON,"toggle_named_roles":TOGGLE,"X1_numbered_roles":X1,
            "MOTM_visible_contacts_not_full_numbered_mapping":J1,"wirepads":PADS,
            "resistor_population":dict(Counter(q[1]for q in R)),"capacitor_population":dict(Counter(q[1]for q in C)),
            "drawing_logical_terminal_incidences":count,
            "prose_sample_tap_alternative":"D","actual_board_sample_tap":None,"actual_board_pin_mapping_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
