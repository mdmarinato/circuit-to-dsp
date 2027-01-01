"""Original six-bit ladder, buffer contacts and gain feedback roles."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUF={1:"v5",2:"bit1_out",3:"bit1_in",4:"bit2_out",5:"bit2_in",6:"bit3_out",7:"bit3_in",8:"gnd",
     9:"bit4_in",10:"bit4_out",11:"bit5_in",12:"bit5_out",14:"bit6_in",15:"bit6_out"}
AMP={1:"amp_out",2:"minus_feedback",3:"ladder1",4:"vn",5:"gnd",6:"gnd",7:"visible_unwired_stub",8:"vp"}
R=[("positive_rail",10,"raw_vp","vp"),("negative_rail",10,"raw_vn","vn"),("output_series",1000,"amp_out","OUT"),
   ("feedback_ground",100000,"minus_feedback","gnd")]
D=[];JACKS={}
for j in range(1,7):
    R.extend([(f"bit{j}_pulldown",100000,f"bit{j}_in","gnd"),(f"bit{j}_branch",200000,f"bit{j}_out",f"ladder{j}")])
    D.append(("1N4148",f"IN{j}",f"bit{j}_in"))
    JACKS[f"IN{j}"]={"S":"gnd","T":f"IN{j}","W":"visible_open_stub"}
for j in range(1,6):R.append((f"ladder_link{j}",100000,f"ladder{j}",f"ladder{j+1}"))
R.append(("ladder_termination",200000,"ladder6","gnd"))
JACKS["OUT"]={"S":"gnd","T":"OUT","W":"visible_open_stub"}
C=(("vp_bulk",1e-5,"vp","gnd"),("vn_bulk",1e-5,"gnd","vn"),("vp_bypass",1e-8,"vp","gnd"),
   ("vn_bypass",1e-8,"gnd","vn"),("buffer_bypass",1e-8,"v5","gnd"))
POWER={1:"raw_vn",2:"raw_vn",3:"gnd",4:"gnd",5:"gnd",6:"gnd",7:"gnd",8:"gnd",9:"raw_vp",10:"raw_vp"}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc077-intake-1154.json").read_bytes()
    if Counter(q[1]for q in R)!={10:2,1000:1,100000:12,200000:7}:raise ValueError("BOM resistor conflict")
    if Counter(q[1]for q in C)!={1e-5:2,1e-8:3}:raise ValueError("BOM capacitor conflict")
    return {"scope":"BMC077_visible_six_bit_ladder_numbered_buffer_and_opamp_roles",
            "intake_sha256":sha256(raw).hexdigest(),"CD4050_visible_numbered_roles":BUF,"CD4050_pins_not_drawn":[13,16],
            "TL072_visible_numbered_roles":AMP,"fixed_resistors":R,"capacitors":C,"diode_directions":D,
            "source_trim":{"value_ohm":100000,"visible_roles":["minus_feedback","amp_out_wiper","amp_out_strapped_end"]},
            "jack_functional_roles":JACKS,"visible_power_header_roles":POWER,
            "regulator_visible_roles":{"1":"v5","2":"gnd","3":"vp"},"source_ground_feedback_prose_pin":7,"source_ground_feedback_drawn_pin":2,
            "actual_native_NC_and_continuity_proven":False,"source_ground_plane_omitted":True,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
