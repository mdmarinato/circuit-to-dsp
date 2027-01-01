"""Literal source endpoint roles, with BOM discrepancies retained separately."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESISTORS=(
("input_feed",120000,"in_buffer","input_cap_minus"),("left_bias_up",10000,"vp","base_l"),("right_bias_up",10000,"vp","base_r"),
("left_bias_down",470,"base_l","shared_bias"),("right_bias_down",470,"base_r","shared_bias"),
("bias_return",2200,"shared_bias","gnd"),("tail_series",1000,"pair_emitters","sink_collector"),
("cutoff_feed",100000,"cutoff_wiper","control_sum"),("fcv_feed",47000,"fcv_wiper","control_sum"),
("trim_feed",100000,"trim_wiper","control_sum"),("negative_offset",150000,"vn","control_sum"),
("sink_base_feed",22000,"vp","sink_base"),("pnp_collector_return",1000,"pnp_collector","gnd"),
("left_readout",10000,"left_cap_minus","readout_minus"),("right_readout",10000,"right_cap_minus","readout_plus"),
("readout_feedback",1000000,"readout","readout_minus"),("readout_reference",1000000,"readout_plus","gnd"),
("out_series",1000,"readout","OUT"),("send_series",1000,"readout","RS"),
("internal_floor",220,"ires_pin1","gnd"),("internal_feed",100000,"ires_wiper","res_first_minus"),
("res_first_feedback",100000,"res_first_out","res_first_minus"),("res_stage_coupling",100000,"res_first_out","res_second_minus"),
("res_second_feedback",220000,"res_second_out","res_second_minus"),("res_to_ladder",39000,"res_second_out","res_cap_minus"),
("external_floor",1000,"xres_pin1","gnd"),("external_feed",100000,"xres_wiper","SB"),
("positive_filter",10,"raw_positive","vp"),("negative_filter",10,"raw_negative","vn"))
DIODES=tuple((side,j,a,b)for side in ("l","r") for j,(a,b) in enumerate(zip(
    ["vp",f"{side}_pre1",f"{side}_pre2",*[f"{side}_stage{k}" for k in range(1,5)]],
    [f"{side}_pre1",f"{side}_pre2",*[f"{side}_stage{k}" for k in range(1,5)],f"collector_{side}"]),1))
CAPS=tuple((f"cross{j}",1e-8,f"l_stage{j}",f"r_stage{j}")for j in range(1,5))+(
    ("input",1e-5,"base_l","input_cap_minus"),("left_readout",1e-5,"l_stage1","left_cap_minus"),
    ("right_readout",1e-5,"r_stage1","right_cap_minus"),("res_return",1e-5,"base_r","res_cap_minus"),("bias",1e-5,"shared_bias","gnd"),
    ("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"),
    ("positive_bypass",1e-8,"vp","gnd"),("negative_bypass",1e-8,"vn","gnd"),
    ("res_feedback",1e-10,"res_second_out","res_second_minus"))
POTS={
    "INLEV":["A100K","gnd","inlev_wiper","IN"],"IRES":["A100K","ires_pin1","ires_wiper","readout"],
    "XRES":["A100K","xres_pin1","xres_wiper","RR"],"CUTOFF":["B100K","vn","cutoff_wiper","vp"],
    "FCV":["B100K","gnd","fcv_wiper","CV1"]}
IC={1:"readout",2:"readout_minus",3:"readout_plus",4:"vp",5:"gnd",6:"res_first_minus",7:"res_first_out",
    8:"res_second_out",9:"res_second_minus",10:"gnd",11:"vn",12:"inlev_wiper",13:"in_buffer",14:"in_buffer"}
BJTS={"left":{"E":"pair_emitters","B":"base_l","C":"collector_l"},"right":{"E":"pair_emitters","B":"base_r","C":"collector_r"},
      "sink":{"E":"gnd","B":"sink_base","C":"sink_collector"},"control":{"E":"sink_base","B":"control_sum","C":"pnp_collector"}}
BOM_R={10:2,220:1,470:2,1000:5,10000:4,22000:1,39000:1,47000:1,100000:6,120000:1,150000:1,220000:1,1000000:2}
BOM_C={1e-8:6,1e-5:7}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc115-intake-1063.json").read_bytes()
    parent=json.loads((ROOT/"database/source-revision-audits/bmc080-visible-connectivity-763.json").read_text())
    rc=Counter(r[1]for r in RESISTORS);cc=Counter(c[1]for c in CAPS)
    if rc-Counter(BOM_R)!=Counter({2200:1})or Counter(BOM_R)-rc:raise ValueError("Resistor discrepancy differs")
    if cc-Counter(BOM_C)!=Counter({1e-10:1})or Counter(BOM_C)-cc:raise ValueError("Capacitor discrepancy differs")
    return {"scope":"BMC115_visible_source_logical_roles_and_BMC080_source_parent_differences",
            "intake_sha256":sha256(raw).hexdigest(),"resistors":RESISTORS,"series_diode_directions":DIODES,"caps":CAPS,
            "led_feedback_branches":[["res_second_out","led_mid_positive","res_second_minus"],["res_second_minus","led_mid_negative","res_second_out"]],
            "pot_numbered_roles":POTS,"trim_logical_roles":["vn","trim_wiper","vp"],"quad_opamp_visible_pins":IC,"BJT_logical_roles":BJTS,
            "switch_roles":{"SA":"res_second_minus","SB":"external_feed","SC":"res_first_minus"},
            "drawn_resistor_count":len(RESISTORS),"drawn_cap_count":len(CAPS),"resistor_extra_ohm":2200,"capacitor_extra_f":1e-10,
            "drawn_pot_types":dict(Counter(v[0]for v in POTS.values())),"bom_pot_types":{"A100K":2,"B100K":3},
            "source_parent_cross_cap_f":parent["schematic_cap_nodes"][0][1],"source_cross_cap_f":1e-8,
            "source_parent_differential_gain":47,"source_differential_gain":100,
            "drawing_control_sum_shunt_absent":True,"prose_control_sum_shunt_ohm":1000,"drawing_pnp_collector_return_ohm":1000,
            "review_roles_not_native_pcb_designators":True,"physical_connectivity_and_fitted_parts_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
