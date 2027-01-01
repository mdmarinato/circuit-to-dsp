"""Literal two-channel source roles and transistor BOM omission."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_intake import pinned
R={};C={};P={};Q={};LED={};U={}
def r(name,val,a,b):R[name]={"ohm":val,"ends":[a,b]}
for i in (1,2):
    def n(x):return f"{x}{i}"
    for role,val,a,b in (
        ("input_series",100000,n("IN"),n("base")),("input_shunt",470,n("base"),"gnd"),
        ("collector_a",10000,n("trim_a"),n("collector_a")),("collector_b",10000,n("trim_b"),n("collector_b")),
        ("tail",22000,n("emitters"),n("control_out")),("gain_feed",220000,n("gain_w"),n("control_minus")),
        ("cv_feed",82000,n("cv_w"),n("control_minus")),("control_feedback",120000,n("control_out"),n("control_minus")),
        ("diff_minus_feed",10000,n("coupled_a"),n("diff_minus")),("diff_plus_feed",10000,n("coupled_b"),n("diff_plus")),
        ("diff_feedback",100000,n("diff_out"),n("diff_minus")),("diff_ground",100000,n("diff_plus"),"gnd"),
        ("clip_series",22000,n("diff_out"),n("clip")),("clip_shunt",220000,n("clip"),"gnd"),
        ("out_feedback",220000,n("amp_out"),n("out_minus")),("out_ground",100000,n("out_minus"),"gnd"),
        ("output_series",1000,n("amp_out"),n("O"))):
        r(n(role),val,a,b)
    for side in ("a","b"):
        C[n(f"coupling_{side}")]={"farad":1e-5,"polarity_order":"positive,negative","ends":[n(f"collector_{side}"),n(f"coupled_{side}")]}
        Q[n(f"transistor_{side}")]={"drawn_label":"2N3904","roles":{"base":n("base")if side=="a" else "gnd","collector":n(f"collector_{side}"),"emitter":n("emitters")}}
    P[n("GAIN")]={"ohm":100000,"label":"B","contacts":{"1":"gnd","2":n("gain_w"),"3":"vp"}}
    P[n("GCV")]={"ohm":100000,"label":"B","contacts":{"1":"gnd","2":n("cv_w"),"3":n("CV")}}
    P[n("OFF")]={"ohm":2000,"contacts":{"drawn_left":n("trim_a"),"wiper":"vp","drawn_right":n("trim_b")}}
    LED[n("positive")]={"anode":n("clip"),"cathode":"gnd"}
    LED[n("negative")]={"anode":"gnd","cathode":n("clip")}
    diff=(3,2,1)if i==1 else(12,13,14);ctrl=(5,6,7)if i==1 else(10,9,8)
    out=(3,2,1)if i==1 else(5,6,7)
    for role,package,pins,nets in (("diff","quad",diff,(n("diff_plus"),n("diff_minus"),n("diff_out"))),
        ("control","quad",ctrl,("gnd",n("control_minus"),n("control_out"))),
        ("output","dual",out,(n("clip"),n("out_minus"),n("amp_out")))):
        U[n(role)]={"package_role":package,"pins":{str(p):net for p,net in zip(pins,nets)}}
for side,rail,external in (("positive","vp","ext_vp"),("negative","vn","ext_vn")):
    r(f"{side}_rail",10,external,rail)
    C[f"{side}_bulk"]={"farad":1e-5,"polarity_order":"positive,negative","ends":[rail,"gnd"]if side=="positive"else["gnd",rail]}
    for i in (1,2):C[f"{side}_bypass{i}"]={"farad":1e-8,"ends":[rail,"gnd"]}
POWER={"quad":{"4":"vp","11":"vn"},"dual":{"8":"vp","4":"vn"}}
PADS=["IN1","IN2","CV1","CV2","O1","O2","GD"]
CONNECTORS={"X1":{str(i):"ext_vn"if i<=2 else "ext_vp"if i>=9 else "gnd"for i in range(1,11)},
            "J1_visible_rows":["ext_vp","gnd","gnd","ext_vn"]}
def measure(directory):
    pinned(directory)
    total=2*(len(R)+len(C)+len(LED))+3*(len(P)+len(Q)+len(U))+4+len(PADS)+14
    return {"scope":"BMC109_visible_dual_signal_and_power_roles_not_numbered_package_or_jack_mapping",
        "resistors":R,"capacitors":C,"opamp_sections":U,"transistors":Q,"LEDs":LED,"tracks":P,
        "power_roles":POWER,"wirepads":PADS,"connector_roles":CONNECTORS,
        "logical_terminal_incidences":total,"resistor_population":dict(Counter(q["ohm"]for q in R.values())),
        "BOM_transistor_population":None,"actual_fitted_transistor_pin_assignment_and_jacks_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
