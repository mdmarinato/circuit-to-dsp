"""Literal BMC101 visible schematic roles, not a physical pin netlist."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
R=(("bias_upper",33000,"vp","bias"),("bias_lower",100000,"bias","gnd"),("mic_feed",33000,"bias","mic"),
   ("input_shunt",100000,"stage1_plus","gnd"),("gain_leg",2200,"stage1_minus","gnd"),
   ("stage2_input",10000,"coupling2","stage2_minus"),("stage2_feedback",47000,"stage2_minus","audio_internal"),
   ("audio_series",1000,"audio_internal","AUD"),("release_series",1000,"release_low","gnd"),
   ("env_series",1000,"env_internal","ENV"),("gate_feed",1000000,"vp","gate_top"),
   ("led_series",10000,"gate_internal","led_anode"),("gate_upper",2700,"gate_rectified","GT"),
   ("gate_lower",2200,"GT","gnd"),("positive_filter",10,"ext_vp","vp"),("negative_filter",10,"ext_vn","vn"))
C=(("bias_bypass",1e-8,"bias","gnd"),("bias_bulk",1e-5,"bias","gnd"),
   ("input_coupling",1e-7,"mic","stage1_plus"),("stage2_coupling",1e-7,"stage1_out","coupling2"),
   ("env_tantalum",4.7e-6,"env_hold","gnd"),("positive_bulk",1e-5,"vp","gnd"),
   ("negative_bulk",1e-5,"gnd","vn"),("positive_bypass",1e-8,"vp","gnd"),("negative_bypass",1e-8,"vn","gnd"))
POTS={"gain":{"track":"A1M","1":"stage1_minus","2":"stage1_out","3":None},
      "release":{"track":"A1M","1":"release_low","2":"release_low","3":"env_hold"},
      "gate":{"track":"B100K","1":"gnd","2":"gate_threshold","3":"gate_top"}}
# All diode roles are anode, cathode as drawn, independent of actual fitted part.
D=(("left_zener","5V_zener","zener_mid","stage2_minus"),("right_zener","5V_zener","zener_mid","audio_internal"),
   ("envelope","1N4148","audio_internal","env_hold"),("gate","1N4148","gate_internal","gate_rectified"),
   ("LED","LED","led_anode","gnd"))
MIC={"upper_visible":"mic","lower_visible":"gnd"}
IC={"1":"stage1_out","2":"stage1_minus","3":"stage1_plus","4":"vp","5":"gnd","6":"stage2_minus",
    "7":"audio_internal","8":"env_internal","9":"env_internal","10":"env_hold","11":"vn","12":"env_internal",
    "13":"gate_threshold","14":"gate_internal"}
X1={str(i):"ext_vn" if i<=2 else "ext_vp" if i>=9 else "gnd" for i in range(1,11)}
J1={"1":"ext_vp","2":"gnd","3":"gnd","4":"ext_vn"}
PADS=("AUD","ENV","GT","0V")

def verify(r,c,p,d,m,ic,x1,j1,pads):
    for given,expected in zip((r,c,p,d,m,ic,x1,j1,pads),(R,C,POTS,D,MIC,IC,X1,J1,PADS)):
        if given!=expected:raise ValueError("Visible literal reviewed role changed")
    return 2*(len(r)+len(c)+len(d))+3*len(p)+len(m)+len(ic)+len(x1)+len(j1)+len(pads)

def measure(directory):
    from collections import Counter
    data=pinned(directory)
    return {"scope":"BMC101_literal_reviewed_visible_schematic_roles_no_physical_pin_remap",
            "source_sha256":sha256(data["documentation.pdf"]).hexdigest(),"resistors":R,"capacitors":C,
            "pots":POTS,"diodes_anode_cathode":D,"mic_symbol_roles":MIC,"TL074_numbered_roles":IC,
            "X1_Eurorack_roles":X1,"J1_alternate_connector_roles":J1,"visible_wirepad_labels":PADS,
            "literal_resistor_population":dict(Counter(v[1]for v in R)),
            "logical_terminal_incidences":verify(R,C,POTS,D,MIC,IC,X1,J1,PADS),
            "explicit_unconnected_gain_contact":"gain.3","actual_capsule_and_zener_parts_qualified":False,
            "native_board_pin_remap_and_continuity_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
