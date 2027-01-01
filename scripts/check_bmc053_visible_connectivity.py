"""Literal revision-2 visible role inventory, separate revision-1 input changes."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc053_intake import pinned
R=(
 ("audio_input_shunt",100000,"AB","gnd"),("mod_input_shunt",100000,"MB","gnd"),
 ("mod_inverter_input",100000,"mod_w","mod_minus"),("mod_inverter_feedback",100000,"mod_inverse","mod_minus"),
 *tuple((f"{kind}_{s}",value,a,b)for s,m in (("P","mod_w"),("N","mod_inverse")) for kind,value,a,b in (
  ("audio_feed",100000,"audio_w",f"ota_{s}_plus"),("audio_shunt",470,f"ota_{s}_plus","gnd"),
  ("rej_feed",100000,f"rej_{s}_w",f"ota_{s}_minus"),("rej_shunt",470,f"ota_{s}_minus","gnd"),
  ("mod_sum",100000,m,f"cv_{s}_minus"),("offset_sum",100000,"offset_w",f"cv_{s}_minus"),
  ("off_trim_feed",330000,f"off_{s}_w",f"cv_{s}_minus"),("cv_feedback",100000,f"pnp_{s}_emitter",f"cv_{s}_minus"),
  ("emitter_ground",10000,f"pnp_{s}_emitter","gnd"),
  ("ota_output_shunt",100000,f"ota_{s}_out","gnd"),("output_buffer_feedback",100000,f"buf_{s}",f"buf_{s}_minus"),
  ("output_series",1000,f"buf_{s}",f"{s}O"))),
 ("negative_inverter_input",100000,"buf_N","neg_inv_minus"),("negative_inverter_feedback",100000,"neg_inv_out","neg_inv_minus"),
 ("balance_upper",47000,"buf_P","bal3"),("balance_lower",47000,"neg_inv_out","bal1"),
 ("balance_feedback",100000,"balance_out","balance_minus"),("final_input",100000,"balance_out","final_minus"),
 ("final_feedback",100000,"final_out","final_minus"),("final_series",1000,"final_out","4O"),
 ("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
C=(("audio_couple",1e-7,"AA","AB"),("mod_couple",1e-7,"MA","MB"),
   ("pos_buffer_feedback",1e-11,"buf_P_minus","buf_P"),("neg_buffer_feedback",1e-11,"buf_N_minus","buf_N"),
   ("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"),
   *tuple((f"bypass{j}_{s}",1e-8,rail,"gnd")for j in range(1,5)for s,rail in (("P","vp"),("N","vn"))))
POTS={"AUDIO":{"1":"gnd","2":"audio_w","3":"audio_buf"},"MOD":{"1":"gnd","2":"mod_w","3":"mod_buf"},
      "OFFSET":{"1":"gnd","2":"offset_w","3":"OI"},
      "REJ+": {"end_pos_symbol":"vp","wiper":"rej_P_w","end_neg_symbol":"vn"},
      "REJ-": {"end_pos_symbol":"vp","wiper":"rej_N_w","end_neg_symbol":"vn"},
      "OFF+": {"end_pos_symbol":"vp","wiper":"off_P_w","end_neg_symbol":"vn"},
      "OFF-": {"end_pos_symbol":"vp","wiper":"off_N_w","end_neg_symbol":"vn"},
      "BAL":{"upper":"bal3","wiper":"balance_minus","lower":"bal1"}}
# Physical package assignment of repeated TL074 section numbers is not visible.
SECTIONS={"audio_buffer":{"3":"AB","2":"audio_buf","1":"audio_buf"},"mod_buffer":{"5":"MB","6":"mod_buf","7":"mod_buf"},
          "mod_inverter":{"3":"gnd","2":"mod_minus","1":"mod_inverse"},
          "positive_cv":{"5":"gnd","6":"cv_P_minus","7":"pnp_P_base"},"negative_cv":{"10":"gnd","9":"cv_N_minus","8":"pnp_N_base"},
          "positive_output_buffer":{"3":"ota_P_out","2":"buf_P_minus","1":"buf_P"},
          "negative_output_buffer":{"12":"ota_N_out","13":"buf_N_minus","14":"buf_N"},
          "negative_inverter":{"5":"gnd","6":"neg_inv_minus","7":"neg_inv_out"},
          "balance_sum":{"10":"gnd","9":"balance_minus","8":"balance_out"},
          "final_inverter":{"12":"gnd","13":"final_minus","14":"final_out"}}
OTA={"1":"pnp_P_collector","2":None,"3":"ota_P_plus","4":"ota_P_minus","5":"ota_P_out","6":"vn",
     "11":"vp","12":"ota_N_out","13":"ota_N_minus","14":"ota_N_plus","15":None,"16":"pnp_N_collector"}
PNP={s:{"emitter":f"pnp_{s}_emitter","base":f"pnp_{s}_base","collector":f"pnp_{s}_collector"}for s in ("P","N")}
DIODES={s:{"anode":f"pnp_{s}_base","cathode":f"cv_{s}_minus"}for s in ("P","N")}
REG={"1":"+5","2":"gnd","3":"vp"}
X1={str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)}
J1={"1":"ext_vp","2":"gnd","3":"gnd","4":"ext_vn"}
PADS={"AI":"AA","AA":"AA","AB":"AB","MI":"MA","MA":"MA","MB":"MB","OI":"OI","+5":"+5","+O":"PO","-O":"NO","4O":"4O","0V":"gnd"}
def measure(directory):
    d=pinned(directory)
    total=2*(len(R)+len(C)+len(DIODES))+3*(len(POTS)+len(SECTIONS)+len(PNP))+len(OTA)+6+len(REG)+len(X1)+len(J1)+len(PADS)
    return {"scope":"BMC053_revision2_literal_visible_roles_not_physical_package_mapping",
            "revision2_sha256":sha256(d["documentation2.pdf"]).hexdigest(),"resistors":R,"capacitors":C,
            "pot_roles_not_physical_numbered_trim_contacts":POTS,"opamp_section_numbered_roles":SECTIONS,
            "visible_opamp_power_contacts_count":6,"OTA_numbered_visible_roles":OTA,
            "OTA_unshown_internal_buffer_pins":[7,8,9,10],"PNP_symbol_roles":PNP,"diode_symbol_roles":DIODES,
            "regulator_visible_roles":REG,"X1":X1,"J1":J1,"wirepads":PADS,
            "resistor_population":dict(Counter(q[1]for q in R)),"capacitor_population":dict(Counter(q[1]for q in C)),
            "visible_logical_terminal_incidences":total,"explicit_open_OTA_diode_bias_pins":[2,15],
            "actual_TL074_package_assignment_or_OTA_unshown_pins_qualified":False,
            "actual_PNP_regulator_physical_orderable_and_board_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
