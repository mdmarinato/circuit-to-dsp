"""Visible BMC106 dual-channel connectivity, not physical connector pin assignment."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc106_intake import pinned

CHANNELS=(1,2)
RESISTORS={}
CAPACITORS={}
TRACKS={}
SECTIONS={}
LEDS={}
for i in CHANNELS:
    def net(role):return f"{role}{i}"
    for role,value,a,b in (
        ("input_reference",100000,net("I"),"gnd"),
        ("pole1_series",1000,net("slew1_end"),net("pole1")),
        ("pole2_series",1000,net("slew2_end"),net("pole2")),
        ("output_series",1000,net("buffered_output"),net("O")),
        ("LED_series",10000,net("buffered_output"),net("LED_anode")),
        ("res_lower",33000,net("res_low"),"gnd"),
        ("res_feedback",10000,net("res_output"),net("res_minus")),
        ("res_ground",10000,net("res_minus"),"gnd")):
        RESISTORS[net(role)]={"ohm":value,"ends":[a,b]}
    CAPACITORS[net("pole1_cap")]={"farad":1e-6,"ends":[net("pole1"),net("res_output")],"BOM":"film"}
    CAPACITORS[net("pole2_cap")]={"farad":1e-6,"ends":[net("pole2"),"gnd"],"BOM":"film"}
    for g,a,b in ((1,net("input_buffer"),net("slew1_end")),(2,net("pole1_buffer"),net("slew2_end"))):
        TRACKS[f"SLEW{i}/{g}"]={"ohm":500000,"taper_label":"A","contacts":{"1":a,"2":b,"3":b}}
    TRACKS[f"RES{i}"]={"ohm":100000,"taper_label":"A","contacts":{"1":net("res_low"),"2":net("res_wiper"),"3":net("buffered_output")}}
    for role,pins,roles in (
        ("input",(3,2,1),(net("I"),net("input_buffer"),net("input_buffer"))),
        ("pole1",(5,6,7),(net("pole1"),net("pole1_buffer"),net("pole1_buffer"))),
        ("pole2",(10,9,8),(net("pole2"),net("buffered_output"),net("buffered_output"))),
        ("resonance",(12,13,14),(net("res_wiper"),net("res_minus"),net("res_output")))):
        SECTIONS[net(role)]={str(pin):n for pin,n in zip(pins,roles)}
    LEDS[net("LED")]={"anode":net("LED_anode"),"cathode":"gnd"}
for side,rail,external in (("positive","vp","external_vp"),("negative","vn","external_vn")):
    RESISTORS[f"{side}_filter"]={"ohm":10,"ends":[external,rail]}
    CAPACITORS[f"{side}_bulk"]={"farad":10e-6,"ends":[rail,"gnd"] if side=="positive" else ["gnd",rail],"polarity_order":"positive,negative"}
    for i in CHANNELS:
        CAPACITORS[f"{side}_bypass{i}"]={"farad":1e-8,"ends":[rail,"gnd"]}
POWER=[{"4":"vp","11":"vn"} for i in CHANNELS]
PADS={name:name for name in ("I1","I2","O1","O2")}|{"0V":"gnd"}
CONNECTOR_ROWS={"J1_visible_top_to_bottom":["external_vp","gnd","gnd","external_vn"],
    "unnumbered_10_position_top_to_bottom":["external_vp"]*2+["gnd"]*6+["external_vn"]*2}
def measure(directory):
    pinned(directory)
    total=2*(len(RESISTORS)+len(CAPACITORS)+len(LEDS))+3*(len(TRACKS)+len(SECTIONS))+sum(map(len,POWER))+len(PADS)+sum(map(len,CONNECTOR_ROWS.values()))
    return {"scope":"BMC106_two_visible_channels_and_power_roles_not_physical_pinout",
            "resistors":RESISTORS,"capacitors":CAPACITORS,"pot_tracks":TRACKS,"opamp_sections":SECTIONS,
            "power_pin_roles":POWER,"LED_symbol_roles":LEDS,"wirepads":PADS,"connector_visible_rows":CONNECTOR_ROWS,
            "logical_terminal_incidences":total,"resistor_population":dict(Counter(v["ohm"]for v in RESISTORS.values())),
            "capacitor_population":dict(Counter(v["farad"]for v in CAPACITORS.values())),
            "actual_jack_normal_and_pin_mapping_qualified":False,"actual_package_assignment_qualified":False,
            "actual_ganged_tracking_and_LED_identity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
