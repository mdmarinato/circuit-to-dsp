"""BMC116 visible analog/PIC roles with no invented firmware or native PCB."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PIC={1:"v5",2:"RT",3:"MT",4:"gate_conditioned",5:"pic_output",6:"freq_adc",7:"repeat_adc",8:"gnd"}
AMP={1:"repeat_raw",2:"repeat_minus",3:"repeat_plus",4:"vp",5:"freq_plus",6:"freq_minus",7:"freq_raw",8:"out_buffer",9:"out_buffer",10:"pic_output",11:"vn",12:"IN",13:"gate_threshold",14:"gate_raw"}
BUS={1:"gnd",2:"IN",3:"gate_conditioned",4:"MT",5:"RT"}
RES=(
("gate_top",100000,"v5","gate_threshold"),("gate_bottom",10000,"gate_threshold","gnd"),("gate_feed",220000,"gate_raw","gate_diode_anode"),
("repeat_main",220000,"repeat_wiper","repeat_minus"),("repeat_fb",100000,"repeat_raw","repeat_minus"),
("repeat_cv",100000,"repeat_mod_wiper","repeat_plus"),("repeat_ref",220000,"repeat_plus","gnd"),("repeat_series",1000,"repeat_raw","repeat_adc"),
("freq_main",220000,"freq_wiper","freq_minus"),("freq_fb",100000,"freq_raw","freq_minus"),
("freq_cv",100000,"freq_mod_wiper","freq_plus"),("freq_ref",220000,"freq_plus","gnd"),("freq_series",1000,"freq_raw","freq_adc"),
("output_series",1000,"out_buffer","OUT"),("led_series",10000,"out_buffer","led_anode"),
("rail_positive",10,"raw_positive","vp"),("rail_negative",10,"raw_negative","vn"))
POTS={"REPEATS":["gnd","repeat_wiper","vn"],"R_MOD":["gnd","repeat_mod_wiper","RCV"],"FREQ":["gnd","freq_wiper","vn"],"F_MOD":["gnd","freq_mod_wiper","FCV"]}
DIODES=[["1N4148","gate_diode_anode","gate_conditioned"],["1N60P","repeat_adc","v5"],["1N60P","gnd","repeat_adc"],
        ["1N60P","freq_adc","v5"],["1N60P","gnd","freq_adc"],["LED","led_anode","gnd"]]
CAPS=[["pic_bypass",1e-8,"v5","gnd"],["repeat_filter",1e-8,"repeat_adc","gnd"],["freq_filter",1e-8,"freq_adc","gnd"],
    ["positive_bypass",1e-8,"vp","gnd"],["negative_bypass",1e-8,"gnd","vn"],
    ["positive_bulk",1e-5,"vp","gnd"],["negative_bulk",1e-5,"gnd","vn"]]
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc116-intake-1080.json").read_bytes()
    if Counter(q[1]for q in RES)!={10:2,1000:3,10000:2,100000:5,220000:5}:raise ValueError("BOM resistor mismatch")
    if Counter(q[1]for q in CAPS)!={1e-8:5,1e-5:2}:raise ValueError("BOM capacitor mismatch")
    return {"scope":"BMC116_source_visible_logical_and_numbered_roles",
        "intake_sha256":sha256(raw).hexdigest(),"PIC_visible_pin_roles":PIC,"quad_visible_pin_roles":AMP,"resistor_bus_roles":BUS,
        "discrete_resistors":RES,"diode_directions":DIODES,"B100K_pot_numbered_roles":POTS,"capacitors":CAPS,
        "regulator_visible_pin_roles":{1:"v5",2:"gnd",3:"vp"},"regulator_drawn_label":"7805L","bom_label":"78L05",
        "resistor_count_discrete":len(RES),"bussed_100k_elements":4,"source_bom_15v_220k_alternative_ohm":270000,
        "actual_firmware_config_bits_timer_ADC_and_rng_qualified":False,"native_board_and_fitted_components_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
