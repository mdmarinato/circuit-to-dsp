"""Visible BMC032 filter, blend and feedback roles; native membership unqualified."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
R=(("buffer_in",100000,"input","buffer_minus"),("buffer_fb",100000,"dry","buffer_minus"),
   ("diff_input",10000,"dry","diff_plus"),("diff_fb",10000,"diff_out","diff_minus"),
   ("diff_lowpass_fb",10000,"lowpass","diff_minus"),
   ("res_lower",4700,"res_low","gnd"),("res_upper",1000,"res_high","bandpass"),
   ("lowpass_series",470,"freq1_end","lp_minus"),("bandpass_series",470,"freq2_w","bp_minus"),
   ("invert_input",100000,"bandpass","inv_minus"),("invert_feedback",100000,"inverted","inv_minus"),
   ("blend_wet",100000,"selected","wet_end"),("blend_dry",100000,"dry","dry_end"),
   ("mix_wet",100000,"wet_end","mix_minus"),("mix_dry",100000,"dry_end","mix_minus"),
   ("mix_feedback",220000,"mix_out","mix_minus"),("output_series",1000,"mix_out","out"),
   ("positive_filter",10,"external_vp","vp"),("negative_filter",10,"external_vn","vn"))
C=(("lp_integrator",20e-9,"lp_minus","lowpass",False),("bp_integrator",20e-9,"bp_minus","bandpass",False),
   ("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True),
   ("positive_bypass_a",.1e-6,"vp","gnd",False),("positive_bypass_b",.1e-6,"vp","gnd",False),
   ("negative_bypass_a",.1e-6,"vn","gnd",False),("negative_bypass_b",.1e-6,"vn","gnd",False))
P={"RES":{"type":"B100K","pins":{"1":"res_high","2":"diff_plus","3":"res_low"}},
   "FREQ/1":{"type":"B100K","pins":{"1-1":"bandpass","1-2":"bandpass","1-3":"freq1_end"}},
   "FREQ/2":{"type":"B100K","pins":{"2-1":"freq2_w","2-2":"freq2_w","2-3":"diff_out"}},
   "BLEND":{"type":"A100K","pins":{"1":"dry_end","2":"gnd","3":"wet_end"}}}
OP={"input_buffer":{"5":"gnd","6":"buffer_minus","7":"dry"},"differential":{"12":"diff_plus","13":"diff_minus","14":"diff_out"},
    "lowpass_integrator":{"1":"lowpass","2":"lp_minus","3":"gnd"},"bandpass_integrator":{"8":"bandpass","9":"bp_minus","10":"gnd"},
    "wet_inverter":{"1":"inverted","2":"inv_minus","3":"gnd"},"blend_mixer":{"5":"gnd","6":"mix_minus","7":"mix_out"}}
SWITCH={"S1":"inverted","S2":"selected","S3":"bandpass"}
BOM_R=Counter({10:2,470:2,1000:2,4700:1,10000:3,100000:8,220000:1})
BOM_C=Counter({.1e-6:4,20e-9:2,10e-6:2})
def verify(res,caps,pots,op,switch):
    if any(a!=b for a,b in ((res,R),(caps,C),(pots,P),(op,OP),(switch,SWITCH))):raise ValueError("Visible source review differs")
    if Counter(r[1]for r in res)!=BOM_R or Counter(c[1]for c in caps)!=BOM_C:raise ValueError("Visible source BOM differs")
    if Counter(p for group in op.values()for p in group)!=Counter({str(i):2 if i in (1,2,3,5,6,7)else 1 for i in (1,2,3,5,6,7,8,9,10,12,13,14)}):
        raise ValueError("Visible signal pin roles differ")
    return 2*len(res)+2*len(caps)+3*len(pots)+sum(len(v)for v in op.values())+4
def measure(directory):
    d=pinned(directory);flat=" ".join(subprocess.check_output(["pdftotext","-f","4","-l","4","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("10 ohm 2","470 ohm 2","1K 2","4.7K 1","10K 3","100K 8","220K 1",".1uf 4",".02uf 2","10 uf Capacitor 2","Power Connecter 1"):
        if phrase not in flat:raise ValueError("Original BOM differs")
    return {"scope":"BMC032_visible_signal_and_supply_logical_role_inventory",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,"capacitors":C,"pots":P,
            "opamp_signal_roles":OP,"switch_wirepad_roles":SWITCH,
            "power_pin_roles":{"TL074":{"4":"vp","11":"vn"},"TL072":{"8":"vp","4":"vn"}},
            "logical_terminal_incidences_excluding_connector":verify(R,C,P,OP,SWITCH),
            "visible_Eurorack_functional_order":["external_vp"]*2+["gnd"]*6+["external_vn"]*2,
            "visible_MOTM_functional_order":["external_vp","gnd","gnd","external_vn"],
            "actual_numbered_header_contact_mapping_unknown":True,"actual_duplicate_pin_package_membership_unknown":True,
            "actual_switch_and_jack_contact_numbers_unknown":True,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
