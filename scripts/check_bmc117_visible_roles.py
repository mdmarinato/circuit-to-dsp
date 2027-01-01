"""Visible BMC117 circuit roles, retaining unknown native contacts."""
import json
from pathlib import Path
from hashlib import sha256
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
PIC={1:"v5",2:"crystal_a",3:"crystal_b",4:"visible_unwired_stub",5:"visible_unwired_stub",6:"pic_output",7:"pitch_adc",8:"gnd"}
AMP={1:"pitch_raw",2:"filter_minus",3:"gnd",4:"vp",5:"gnd",6:"pitch_sum",7:"pitch_inverted",8:"comparator_raw",9:"comparator_threshold",10:"pic_output",11:"vn",12:"output_divided",13:"buffer_out",14:"buffer_out"}
R=(
("positive_rail",10,"raw_vp","vp"),("negative_rail",10,"raw_vn","vn"),
("pitch_series",1000,"pitch_raw","pitch_adc"),("output_series",1000,"buffer_out","O"),
("fine_input",1000000,"fine_wiper","pitch_sum"),("coarse_input",100000,"coarse_wiper","pitch_sum"),
("cv_input",100000,"cv_wiper","pitch_sum"),("one_oct_input",150000,"1V","trim_wiper"),
("sum_feedback",100000,"pitch_inverted","pitch_sum"),("filter_input",100000,"pitch_inverted","filter_minus"),
("filter_feedback",100000,"pitch_raw","filter_minus"),("threshold_top",100000,"v5","comparator_threshold"),
("threshold_bottom",100000,"comparator_threshold","gnd"),("output_top",120000,"comparator_raw","output_divided"),
("output_bottom",100000,"output_divided","gnd"))
C=(("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn"),
("positive_bypass",1e-8,"vp","gnd"),("negative_bypass",1e-8,"gnd","vn"),
("pic_bypass",1e-8,"v5","gnd"),("pitch_passive",1e-8,"pitch_adc","gnd"),
("pitch_active",1e-9,"pitch_raw","filter_minus"),("crystal_a",22e-12,"crystal_a","gnd"),("crystal_b",22e-12,"crystal_b","gnd"))
POTS={"FINE":{"value_ohm":100000,"label":"B100K","visible_numbered":{"1":"gnd","2":"fine_wiper","3":"v5"}},
      "COARSE":{"value_ohm":100000,"label":"B100K","visible_numbered":{"1":"gnd","2":"coarse_wiper","3":"v5"}},
      "FCV":{"value_ohm":100000,"label":"A100K","visible_numbered":{"1":"gnd","2":"cv_wiper","3":"CV"}},
      "TUNE":{"value_ohm":25000,"visible_roles":["unwired_upper_stub","trim_wiper","pitch_sum"]}}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc117-intake-1099.json").read_bytes()
    if Counter(x[1]for x in R)!={10:2,1000:2,100000:8,120000:1,150000:1,1000000:1}:raise ValueError("BOM resistor discrepancy")
    if Counter(x[1]for x in C)!={1e-8:4,1e-5:2,1e-9:1,22e-12:2}:raise ValueError("BOM capacitor discrepancy")
    return {"scope":"BMC117_visible_source_components_and_numbered_amplifier_PIC_roles","intake_sha256":sha256(raw).hexdigest(),
            "PIC_visible_pin_roles":PIC,"quad_visible_pin_roles":AMP,"fixed_resistors":R,"capacitors":C,"potentiometers":POTS,
            "clamp_directions":[["pitch_adc","v5"],["gnd","pitch_adc"]],"bom_diode_label":"1N60P or other Schottky",
            "regulator_visible_roles":{1:"v5",2:"gnd",3:"vp"},"regulator_drawing":"7805L","regulator_BOM":"7805 TO-92",
            "visible_named_pads":["GD","1V","CV","O"],"power_connector_numbered_roles_known":False,
            "physical_no_connect_on_PIC_pins_4_5_proven":False,"native_board_complete":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
