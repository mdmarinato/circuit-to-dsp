"""Original four comparator paths, cross-coupled NOR roles and capacitor alternatives."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AMP={1:"1off_raw",2:"threshold",3:"1off_edge",4:"vp",5:"1on_edge",6:"threshold",7:"1on_raw",
     8:"2off_raw",9:"threshold",10:"2off_edge",11:"vn",12:"2on_edge",13:"threshold",14:"2on_raw"}
NOR={1:"reset1",2:"qbar1",3:"q1",4:"qbar1",5:"q1",6:"set1",7:"gnd",
     8:"reset2",9:"qbar2",10:"q2",11:"qbar2",12:"q2",13:"set2",14:"vp"}
R=[("positive_rail",10,"raw_vp","vp"),("negative_rail",10,"raw_vn","vn"),
   ("threshold_top",100000,"vp","threshold"),("threshold_bottom",1000,"threshold","gnd")]
D=[];C=[];JACKS={}
for k,side in (("1off","reset1"),("1on","set1"),("2off","reset2"),("2on","set2")):
    R.extend([(k+"_shunt",100000,k+"_edge","gnd"),(k+"_logic_pull",100000,side,"gnd")])
    C.append((k+"_coupling",1e-8,k+"_tip",k+"_edge"))
    D.append(("1N4148",k+"_raw",side))
    JACKS[k.upper()]={"S":"gnd","T":k+"_tip","W":"visible_open_stub"}
for k in (1,2):
    q=f"q{k}";out=f"out{k}";led=f"led{k}_anode"
    R.extend([(out+"_series",2700,q,out),(out+"_shunt",2200,out,"gnd"),(led+"_series",1000,q,led)])
    D.append(("LED",led,"gnd"))
    JACKS[f"{k}OUT"]={"S":"gnd","T":out,"W":"visible_open_stub"}
C.extend([("logic_bypass",1e-8,"vp","gnd"),("opamp_positive_bypass",1e-8,"vp","gnd"),
          ("opamp_negative_bypass",1e-8,"gnd","vn"),("positive_bulk",1e-5,"vp","gnd"),("negative_bulk",1e-5,"gnd","vn")])
POWER={1:"raw_vn",2:"raw_vn",3:"gnd",4:"gnd",5:"gnd",6:"gnd",7:"gnd",8:"gnd",9:"raw_vp",10:"raw_vp"}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc071-intake-1129.json").read_bytes()
    if Counter(x[1]for x in R)!={10:2,1000:3,2200:2,2700:2,100000:9}:raise ValueError("BOM resistor conflict")
    if Counter(x[1]for x in C)!={1e-8:7,1e-5:2}:raise ValueError("Drawn capacitor conflict")
    return {"scope":"BMC071_visible_logical_comparator_and_dual_NOR_cross_coupled_roles",
            "intake_sha256":sha256(raw).hexdigest(),"quad_visible_pin_roles":AMP,"NOR_visible_pin_roles":NOR,
            "fixed_resistors":R,"drawn_capacitors":C,"BOM_ceramic_alternative_f":1e-7,
            "diode_directions":D,"jack_functional_roles":JACKS,"visible_power_header_roles":POWER,
            "NOR_logic_supply_filtered_positive_and_ground":True,"source_ground_plane_omitted":True,
            "installed_capacitors_powerup_state_native_jack_contacts_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
