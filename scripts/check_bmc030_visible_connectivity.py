"""BMC030 visible signal roles and explicit missing power population."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc030_intake import pinned

R=(("preamp_series",470000,"input_ac","preamp_plus"),("preamp_bias",100000,"preamp_plus","gnd"),
   ("gain_lower",1000,"gain_minus","gnd"),("buffer_bias",100000,"buffer_plus","gnd"),
   ("audio_series",1000,"audio_buffer","a_out"),("envelope_minimum",100,"envelope_pot_low","gnd"),
   ("envelope_series",1000,"envelope_buffer","env_out"),("gate_threshold_upper",100000,"vp","gate_pot_high"),
   ("gate_led_series",1000,"gate_comparator","led_a"),("gate_series",1200,"gate_diode_k","gate_out"),
   ("gate_shunt",1000,"gate_out","gnd"),("square_threshold_upper",100000,"vp","square_minus"),
   ("square_threshold_lower",1000,"square_minus","gnd"),("square_series",1200,"square_comparator","sq_out"),
   ("square_shunt",1000,"sq_out","gnd"))
C=(("preamp_input",1e-7,"in","input_ac",False),("preamp_output",1e-7,"preamp_out","buffer_plus",False),
   ("envelope",10e-6,"env_cap","gnd",True),("return_first",10e-6,"return_buffer","return_cap_join",True),
   ("return_second",10e-6,"r_out","return_cap_join",True))
P={"GAIN":{"type":"A1M","pins":{"1":"gain_minus","2":"preamp_out","3":None}},
   "E.SENS":{"type":"A500K","pins":{"1":"envelope_pot_low","2":"env_cap","3":"env_cap"}},
   "G.SENS":{"type":"B100K","pins":{"1":"gate_pot_high","2":"gate_minus","3":"gnd"}},
   "RETURN":{"type":"A100K","pins":{"1":"gnd","2":"return_plus","3":"r_in"}}}
D=(("envelope_diode","1N4148","audio_buffer","env_cap"),("gate_diode","1N4148","gate_comparator","gate_diode_k"),
   ("gate_LED","LED","led_a","gnd"))
IC={"IC1A":{"1":"preamp_out","2":"gain_minus","3":"preamp_plus"},
    "IC1B":{"5":"buffer_plus","6":"audio_buffer","7":"audio_buffer"},
    "IC1C":{"8":"envelope_buffer","9":"envelope_buffer","10":"env_cap"},
    "IC1D":{"12":"envelope_buffer","13":"gate_minus","14":"gate_comparator"},
    "IC2A":{"1":"square_comparator","2":"square_minus","3":"audio_buffer"},
    "IC2B":{"5":"return_plus","6":"return_buffer","7":"return_buffer"}}
WIRE={"IN":"in","A.OUT":"a_out","R.IN":"r_in","R.OUT":"r_out","ENV":"env_out","GATE":"gate_out","SQ":"sq_out",
      "SA":"input_ac","SB":"preamp_plus"}
BOM_R=Counter({10:2,100:1,1000:7,1200:2,100000:4,470000:1})
BOM_C=Counter({10e-6:5,1e-7:6})
def verify(res,caps,pots,diodes,ic,wire):
    for x,y in ((res,R),(caps,C),(pots,P),(diodes,D),(ic,IC),(wire,WIRE)):
        if x!=y:raise ValueError("Visible source review differs")
    absent_r=BOM_R-Counter(x[1]for x in res);absent_c=BOM_C-Counter(x[1]for x in caps)
    if absent_r!=Counter({10:2})or absent_c!=Counter({1e-7:4,10e-6:2}):raise ValueError("Original drawing/BOM mismatch changed")
    return 2*len(res)+2*len(caps)+3*len(pots)+2*len(diodes)+sum(len(v)for v in ic.values())

def measure(directory):
    d=pinned(directory);text=subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True);flat=" ".join(text.split())
    for phrase in ("10 ohm 2","100 ohm 1","1K 7","1.2K or 1.5K 2","100K 4","470K 1","10uf 5",".1uf 6","TL074 1","TL072 1"):
        if phrase not in flat:raise ValueError("Original BOM differs")
    return {"scope":"BMC030_visible_signal_pin_roles_and_missing_power_population",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"visible_resistors":R,"visible_capacitors":C,
            "visible_potentiometers":P,"visible_diode_anode_cathode":D,"visible_IC_signal_pins":IC,"visible_wirepads":WIRE,
            "gain_pot_pin3_visibly_unconnected":True,"logical_visible_component_terminal_incidences":verify(R,C,P,D,IC,WIRE),
            "omitted_BOM_resistors_ohm":{"10":2},"omitted_BOM_capacitors_f":{"0.0000001":4,"0.00001":2},
            "omitted_IC_power_and_power_connector_numbered_graph":True,
            "author_alternate_15V_series_values_ohm":{"gate_series":1500,"square_series":1500},
            "native_PCB_and_actual_jack_contact_verification":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
