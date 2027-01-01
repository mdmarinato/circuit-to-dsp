"""Original visible counter, mux, shared wiper and panel header signal roles."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc112_intake import pinned
COUNTER={"1":"clk_cmos","2":"reset_cmos","12":"Q1","11":"Q2","9":"Q3","6":"Q4","5":"Q5","4":"Q6","3":"Q7_drawn_unconnected"}
CHANNEL_PINS=(13,14,15,12,1,5,2,4)
MUX={}
TRACKS={}
BUFFERS={}
for i in range(8):
    TRACKS[f"STEP{i+1}"]={"ohm":100000,"contacts":{"1":"gnd","2":f"step{i+1}","3":"range_bank"}}
for j,divider in enumerate((1,2,4,8)):
    MUX[str(divider)]={str(k):f"step{i+1}"for i,k in enumerate(CHANNEL_PINS)}|{
        "3":f"mux{divider}","6":"gnd","11":f"Q{j+1}","10":f"Q{j+2}","9":f"Q{j+3}"}
    p,m,o=((10,9,8),(12,13,14),(3,2,1),(5,6,7))[j]
    BUFFERS[str(divider)]={str(p):f"mux{divider}",str(m):f"raw{divider}",str(o):f"raw{divider}"}
HEADER={"1":"reset_coupled","2":"clock_in","3":"raw8","4":"raw4","5":"step4","6":"step8","7":"step5","8":"step7",
        "10":"5v","12":"raw1","13":"raw2","14":"step1","15":"step2","16":"step3","17":"step6","18":"gnd"}
def measure(directory):
    pinned(directory)
    # The exact p3 signal drawing leaves Q7 open; the overlapping power
    # cluster and physical inter-board position mapping are not decoded here.
    return {"scope":"BMC112_visible_numbered_signal_and_panel_header_roles_not_complete_power_or_PCB",
        "counter_visible_signal_pins":COUNTER,"mux_visible_signal_pins":MUX,"shared_step_tracks":TRACKS,
        "buffer_visible_section_pins":BUFFERS,"panel_header_signal_labels":HEADER,
        "comparator_visible_section_pins":{"clock":{"3":"threshold","2":"clock_in","1":"clock_raw"},
            "reset":{"5":"reset_coupled","6":"threshold","7":"reset_raw"}},
        "header_label_count":len(HEADER),"header_numbers_not_shown":[9,11],
        "counter_Q7_drawn_unconnected":True,"actual_physical_header_order_and_power_assignment_qualified":False,
        "actual_jack_numbered_contacts_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
