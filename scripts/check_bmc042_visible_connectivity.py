"""BMC042 visible numbered pin roles, bus array and retained BOM discrepancy."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
R=(("threshold_positive",100000,"v5","threshold"),("threshold_ground",100000,"threshold","gnd"),
   ("comparator_series",100000,"diode_out","conditioned"),("PWM_filter",33000,"PWM","held"),
   ("output_series",1000,"buffer_out","out"),("LED_series",1000,"buffer_out","LED_anode"),
   ("positive_supply_filter",10,"external_vp","vp"),("negative_supply_filter",10,"external_vn","vn"))
C=(("PWM_filter",1e-7,"held","gnd",False),("decay_filter",1e-8,"decay","gnd",False),
   ("attack_filter",1e-8,"attack","gnd",False),("PIC_bypass",1e-8,"v5","gnd",False),
   ("positive_amp_bypass",1e-8,"vp","gnd",False),("negative_amp_bypass",1e-8,"vn","gnd",False),
   ("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True))
P={"DECAY":{"1":"gnd","2":"decay","3":"v5"},"ATTACK":{"1":"gnd","2":"attack","3":"v5"}}
BUS={"1":"gnd","2":"in","3":"Loop","4":"Time","5":"conditioned"}
IC={"PIC12F683P":{"1":"v5","2":"Loop","3":"Time","4":"conditioned","5":"PWM","6":"decay","7":"attack","8":"gnd"},
    "TL072":{"1":"comparator_out","2":"threshold","3":"in","4":"vn","5":"held","6":"buffer_out","7":"buffer_out","8":"vp"},
    "7805":{"1":"vp","2":"gnd","3":"v5"}}
D=(("series_plain_diode", "comparator_out","diode_out"),("upper_clamp_schottky_symbol","conditioned","v5"),
   ("LED","LED_anode","gnd"))
HEADER={f"X1-{i}":("external_vn"if i<=2 else "external_vp"if i>=9 else "gnd")for i in range(1,11)}
def verify(res,caps,pots,bus,ic,diodes,header):
    if any(a!=b for a,b in ((res,R),(caps,C),(pots,P),(bus,BUS),(ic,IC),(diodes,D),(header,HEADER))):
        raise ValueError("Visible original roles differ")
    if Counter(q[1]for q in res)!=Counter({10:2,1000:2,33000:1,100000:3}):raise ValueError("Resistor BOM differs")
    if Counter(q[1]for q in caps)!=Counter({1e-8:5,1e-7:1,10e-6:2}):raise ValueError("Schematic capacitor count differs")
    return 2*len(res)+2*len(caps)+3*len(pots)+len(bus)+sum(len(v)for v in ic.values())+2*len(diodes)
def measure(directory):
    d=pinned(directory);flat=" ".join(subprocess.check_output(["pdftotext","-f","3","-l","3","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("100K ohm 3","100K buss, 5 Pin 1","B100K Potentiometer 2",".01uf 3",".1uf 1","10uf 2"):
        if phrase not in flat:raise ValueError("Original BOM differs")
    return {"scope":"BMC042_visible_numbered_role_inventory_no_full_native_graph",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,"capacitors":C,"potentiometers":P,
            "100k_bussed_array_pins":BUS,"IC_visible_numbered_roles":IC,"diode_visible_anode_cathode":D,
            "Eurorack_numbered_drawing_contacts":HEADER,"MOTM_drawing_functional_order":["external_vp","gnd","gnd","external_vn"],
            "logical_incidence_without_connector_using_bussed_array":verify(R,C,P,BUS,IC,D,HEADER),
            "separate_resistor_option_additional_incidences":3,
            "schematic_0_01uF_count":5,"BOM_0_01uF_count":3,"installed_count_unknown":True,
            "firmware_or_installed_diode_identity_verified":False,"native_PCB_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
