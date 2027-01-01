"""Literal two clock revisions and the one detailed filter; no duplicated second section."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc034_intake import pinned
CLOCK_COMMON=(("cv_sum",100000,"fmod_w","frequency_sum"),("frequency_feedback",100000,"frequency_sum","threshold"),
              ("clock_return",100000,"CT","gnd"),("schmitt_triangle",1000,"triangle","schmitt_plus"),
              ("schmitt_feedback",2200,"square","schmitt_plus"),("integrator_feed",470,"square","triangle_minus"))
CLOCK_R={
 "version1":CLOCK_COMMON+(("freq_sum",100000,"freq_w","frequency_sum"),("freq_negative_feed",4700,"vn","freq_lower")),
 "version1_1":CLOCK_COMMON+(("freq_sum",180000,"freq_w","frequency_sum"),("clock_normal_series",47000,"triangle","CS"))}
CLOCK_POTS={
 "version1":{"FMOD":{"1":"gnd","2":"fmod_w","3":"CV","drawing_taper":"B100K"},"FREQ":{"1":"freq_lower","2":"freq_w","3":"vp","drawing_taper":"A100K"}},
 "version1_1":{"FMOD":{"1":"gnd","2":"fmod_w","3":"CV","drawing_taper":"A100K"},"FREQ":{"1":"vn","2":"freq_w","3":"vp","drawing_taper":"A100K"}}}
LF347={"1":"triangle","2":"triangle_minus","3":"gnd","4":"vp","5":"schmitt_plus","6":"gnd","7":"square",
       "8":"threshold","9":"frequency_sum","10":"gnd","11":"vn","12":"CT","13":"threshold","14":"switch_command"}
FILTER_R=(("input_return",100000,"IN1","gnd"),("input_feed",10000,"IN1","hp_plus"),
          ("hp_feedback",10000,"hp","hp_minus"),("lp_feedback",10000,"lp","hp_minus"),
          ("resonance_ground",2200,"res_ground_end","gnd"),("resonance_bp",20000,"bp","res_bp_end"),
          ("bp_permanent_feed",470000,"hp","bp_minus"),("bp_switched_feed",1000,"switch1_out","bp_minus"),
          ("lp_permanent_feed",470000,"bp","lp_minus"),("lp_switched_feed",1000,"switch4_out","lp_minus"),
          ("hp_series",1000,"hp","HP1"),("bp_series",1000,"bp","BP1"),("lp_series",1000,"lp","LP1"))
FILTER_CAP=(("bp_integrator",22e-9,"bp_minus","bp"),("lp_integrator",22e-9,"lp_minus","lp"))
FILTER_POT={"RES1":{"1":"res_bp_end","2":"hp_plus","3":"res_ground_end","drawing_taper":"B100K"}}
TL074_VISIBLE={"1":"hp","2":"hp_minus","3":"hp_plus","4":"vp","5":"gnd","6":"bp_minus","7":"bp","8":"lp","9":"lp_minus","10":"gnd","11":"vn"}
DG202_VISIBLE={"1":"switch_command","2":"hp","3":"switch1_out","4":"vn","5":"gnd","13":"vp","14":"switch4_out","15":"bp","16":"switch_command"}
DG202_PROSE_ONLY={"8":"switch_command","9":"switch_command"}
POWER_R=(("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
POWER_CAP=(("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"),
           *tuple((f"bypass{j}_{side}",1e-8,rail,"gnd")for j in range(4)for side,rail in (("p","vp"),("n","vn"))))
X1={str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)}
J1={"top":"ext_vp","middle_upper":"gnd","middle_lower":"gnd","bottom":"ext_vn"}
PADS={name:name for name in ("IN1","CV","CT","CS","HP1","BP1","LP1")}|{"GND":"gnd"}
def measure(directory):
    d=pinned(directory)
    counts={}
    for rev,rs in CLOCK_R.items():
        # Logical contacts of the visible roles only; no hidden second channel or inferred jack contact.
        counts[rev]=2*(len(rs)+len(FILTER_R)+len(POWER_R)+1+len(FILTER_CAP)+len(POWER_CAP))+3*(len(CLOCK_POTS[rev])+1)+len(LF347)+len(TL074_VISIBLE)+len(DG202_VISIBLE)+2+len(X1)+len(J1)+len(PADS)
    return {"scope":"BMC034_two_literal_clock_revisions_one_visible_filter_not_full_board",
            "source_sha256":{n:sha256(d[n]).hexdigest()for n in ("documentation.pdf","documentation1.pdf","documentation2.pdf")},
            "clock_resistors":CLOCK_R,"clock_integrator_cap_f":1e-9,"clock_pots":CLOCK_POTS,"LF347_numbered_visible":LF347,
            "visible_filter_resistors":FILTER_R,"visible_filter_caps_drawing":FILTER_CAP,"visible_filter_pot":FILTER_POT,
            "TL074_visible_roles":TL074_VISIBLE,"DG202_visible_roles":DG202_VISIBLE,"DG202_prose_only_controls":DG202_PROSE_ONLY,
            "DG202_other_signal_pins_not_drawn":[6,7,10,11],"DG202_pin12_not_drawn":True,
            "TL072_visible_power_roles":{"8":"vp","4":"vn"},"power_resistors":POWER_R,"power_caps":POWER_CAP,
            "X1_visible_roles":X1,"MOTM_visible_contacts_no_numbered_assignment":J1,"wirepads":PADS,
            "visible_logical_terminal_incidence_counts":counts,
            "version1_clock_normal_connector_role":"CS directly at triangle","version1_1_clock_normal_connector_role":"CS through 47k",
            "clock_jack_physical_pin_mapping_qualified":False,"other_filter_signal_pin_mapping_qualified":False,
            "actual_first_board_ground_jumper_population":None,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
