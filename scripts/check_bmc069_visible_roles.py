"""BMC069 visible twin input routes, four output branches and power contacts."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AMP={1:"rise1_raw",2:"th_plus",3:"edge1",4:"vp",5:"th_minus",6:"edge2",7:"fall2_raw",8:"rise2_raw",
     9:"th_plus",10:"edge2",11:"vn",12:"th_minus",13:"edge1",14:"fall1_raw"}
R=[("plus_rail",10,"raw_vp","vp"),("minus_rail",10,"raw_vn","vn"),
   ("rise_ref_top",100000,"vp","th_plus"),("rise_ref_bottom",1000,"th_plus","gnd"),
   ("fall_ref_top",100000,"vn","th_minus"),("fall_ref_bottom",1000,"th_minus","gnd"),
   ("edge1_shunt",100000,"edge1","gnd"),("edge2_shunt",100000,"edge2","gnd")]
DIODES=[]
for label in ("rise1","fall1","rise2","fall2"):
    R.extend([(label+"_led",1000,label+"_raw",label+"_led_anode"),(label+"_series",2700,label+"_signal_cathode",label+"_out"),(label+"_shunt",2200,label+"_out","gnd")])
    DIODES.extend([("LED",label+"_led_anode","gnd"),("switching",label+"_raw",label+"_signal_cathode")])
C=[("edge1",1e-8,"IN1_tip","edge1"),("edge2",1e-8,"IN2_tip","edge2"),("vp_bypass",1e-8,"vp","gnd"),
   ("vn_bypass",1e-8,"gnd","vn"),("vp_bulk",1e-5,"vp","gnd"),("vn_bulk",1e-5,"gnd","vn")]
JACKS={"IN1":{"S":"gnd","T":"IN1_tip","W":"visible_open_stub"},"IN2":{"S":"gnd","T":"IN2_tip","W":"IN1_tip"}}
for label in ("rise1","fall1","rise2","fall2"):
    JACKS[label.upper()]={"S":"gnd","T":label+"_out","W":"visible_open_stub"}
POWER={1:"raw_vn",2:"raw_vn",3:"gnd",4:"gnd",5:"gnd",6:"gnd",7:"gnd",8:"gnd",9:"raw_vp",10:"raw_vp"}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc069-intake-1109.json").read_bytes()
    if Counter(x[1]for x in R)!={10:2,1000:6,2200:4,2700:4,100000:4}:raise ValueError("BOM resistor discrepancy")
    if Counter(x[1]for x in C)!={1e-8:4,1e-5:2}:raise ValueError("BOM capacitor discrepancy")
    return {"scope":"BMC069_original_visible_logical_jack_and_power_numbered_roles",
            "intake_sha256":sha256(raw).hexdigest(),"quad_visible_pin_roles":AMP,"resistors":R,"capacitors":C,"diode_directions":DIODES,
            "source_jack_functional_roles":JACKS,"visible_power_header_roles":POWER,"jack_BOM":"PJ-323M",
            "source_ground_plane_omitted":True,"physical_jack_contact_pin_mapping_verified":False,
            "actual_comparator_and_board_continuity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
