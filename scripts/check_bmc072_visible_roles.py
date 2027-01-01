"""Original comparator, three logic gates and single-positive-rail source roles."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CMP={1:"logic2",2:"logic1",3:"v5",4:"threshold",5:"sense1",6:"threshold",7:"sense2",
     8:"threshold",9:"sense3",10:"threshold",11:"sense4",12:"gnd",13:"logic4",14:"logic3"}
GATE={1:"logic1",2:"logic2",3:"q12",4:"qall",5:"q12",6:"q34",7:"gnd",8:"logic4",9:"logic3",
      10:"q34",11:"visible_unwired_stub",12:"gnd",13:"gnd",14:"v5"}
R=[("positive_rail",10,"raw_vp","vp"),("threshold_top",100000,"v5","threshold"),("threshold_bottom",1000,"threshold","gnd")]
D=[];JACKS={}
for j in range(1,5):
    R.extend([(f"input{j}_series",100000,f"diode{j}_cathode",f"sense{j}"),(f"input{j}_shunt",100000,f"sense{j}","gnd"),
              (f"pullup{j}",10000,"v5",f"logic{j}")])
    D.append(("1N4148",f"IN{j}",f"diode{j}_cathode"))
    JACKS[f"IN{j}"]={"S":"gnd","T":f"IN{j}","W":"visible_open_stub"}
for label in ("12","34","all"):
    q=f"q{label}";out=f"OUT{label.upper()}";led=f"led{label}_anode"
    R.extend([(out+"_series",1000,q,out),(led+"_series",1000,q,led)])
    D.append(("LED",led,"gnd"));JACKS[out]={"S":"gnd","T":out,"W":"visible_open_stub"}
C=(("input_bulk",1e-5,"vp","gnd"),("output_bulk",1e-5,"v5","gnd"),
   ("comparator_decoupling",1e-8,"v5","gnd"),("logic_decoupling",1e-8,"v5","gnd"))
POWER={1:"unresolved_unterminated_group_1_2",2:"unresolved_unterminated_group_1_2",3:"gnd",4:"gnd",5:"gnd",6:"gnd",7:"gnd",8:"gnd",9:"raw_vp",10:"raw_vp"}
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc072-intake-1141.json").read_bytes()
    if Counter(q[1]for q in R)!={10:1,1000:7,10000:4,100000:9}:raise ValueError("BOM resistor conflict")
    if Counter(q[1]for q in C)!={1e-8:2,1e-5:2}:raise ValueError("Drawn capacitor count conflict")
    return {"scope":"BMC072_original_visible_LM339_CD4081_and_single_positive_supply_roles",
            "intake_sha256":sha256(raw).hexdigest(),"LM339_visible_numbered_roles":CMP,"CD4081_visible_numbered_roles":GATE,
            "fixed_resistors":R,"drawn_capacitors":C,"BOM_ceramic_alternative_f":1e-7,
            "diode_directions":D,"jack_functional_roles":JACKS,"visible_header_roles":POWER,
            "regulator_visible_roles":{"1":"v5","2":"gnd","3":"vp"},"source_regulator_drawing":"7805L","source_regulator_BOM":"7805 TO-92",
            "unused_logic_gate_output_native_no_connect_proven":False,"power_header_negative_group_native_no_connect_proven":False,
            "source_ground_plane_omitted":True,"alternative_installed_chip_native_contact_and_ground_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
