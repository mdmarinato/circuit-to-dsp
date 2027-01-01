"""Original trigger-to-gate logical source roles and alternative supply population."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AMP={1:"control_inverted",2:"control_sum_minus",3:"gnd",4:"vp",5:"gnd",6:"control_second_minus",
     7:"length_threshold",8:"output_raw",9:"length_threshold",10:"timing_cap",11:"vn",12:"trigger_sense",13:"trigger_threshold",14:"trigger_raw"}
R=(("positive_rail",10,"raw_vp","vp"),("negative_rail",10,"raw_vn","vn"),("length_floor",1000,"length_pin3","gnd"),
   ("length_upper",22000,"vp","length_pin1"),("length_input",100000,"length_wiper","control_sum_minus"),("cv_input",100000,"cv_wiper","control_sum_minus"),
   ("control_feedback",100000,"control_inverted","control_sum_minus"),("second_input",100000,"control_inverted","control_second_minus"),
   ("second_feedback",100000,"length_threshold","control_second_minus"),("trigger_ref_top",100000,"vp","trigger_threshold"),
   ("trigger_ref_bottom",1000,"trigger_threshold","gnd"),("trigger_shunt",100000,"trigger_sense","gnd"),
   ("timing_bleed",100000,"timing_cap","gnd"),("output_LED",1000,"output_raw","led_anode"),
   ("output_series",2700,"signal_cathode","OUT"),("output_shunt",2200,"OUT","gnd"))
C=(("gate_input",1e-8,"G","trigger_sense"),("timing",1e-5,"timing_cap","gnd"),("positive_bypass",1e-8,"vp","gnd"),
   ("negative_bypass",1e-8,"gnd","vn"),("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"))
POTS={"LENGTH":{"label":"A100K","visible_numbered_roles":{1:"length_pin1",2:"length_wiper",3:"length_pin3"}},
      "CV":{"label":"A100K","visible_numbered_roles":{1:"gnd",2:"cv_wiper",3:"C"}}}
POWER={1:"raw_vn",2:"raw_vn",3:"gnd",4:"gnd",5:"gnd",6:"gnd",7:"gnd",8:"gnd",9:"raw_vp",10:"raw_vp"}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc070-intake-1119.json").read_bytes()
    if Counter(x[1]for x in R)!={10:2,1000:3,2200:1,2700:1,22000:1,100000:8}:raise ValueError("BOM resistor discrepancy")
    if Counter(x[1]for x in C)!={1e-8:3,1e-5:3}:raise ValueError("BOM capacitor discrepancy")
    return {"scope":"BMC070_visible_source_components_pins_shared_trigger_node_and_rail_options",
            "intake_sha256":sha256(raw).hexdigest(),"quad_visible_pin_roles":AMP,"fixed_resistors":R,"capacitors":C,
            "pots":POTS,"diode_directions":[["1N4148","trigger_raw","timing_cap"],["1N4148","output_raw","signal_cathode"],["LED","led_anode","gnd"]],
            "source_named_wiring_pads":{"G":"capacitor_coupled","T":"trigger_sense_direct","C":"cv_input","OUT":"output","0V":"gnd"},
            "eurorack_visible_numbered_roles":POWER,"MOTM_visible_top_to_bottom_roles":["raw_vp","gnd","gnd","raw_vn"],
            "MOTM_pin_numbers_proven":False,"output_series_15v_alternative_ohm":3300,"source_ground_plane_omitted":True,
            "native_full_board_and_fitted_components_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
