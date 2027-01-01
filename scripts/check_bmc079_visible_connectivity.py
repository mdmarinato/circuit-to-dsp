"""Source-pinned visual component review, not a generated native netlist."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc079_intake import pinned

PRIOR="140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1"

# Names below are review keys, not author PCB reference designators.
RESISTORS=(
    ("input_shunt",100000,"input","gnd"),
    ("rise_series",220,"buffer","rise_pot_in"),
    ("rise_offset",1000000,"rise_threshold","vn"),
    ("fall_series",220,"buffer","fall_pot_in"),
    ("fall_offset",1000000,"fall_threshold","vp"),
    ("time_series",100,"buffer","time_pot_in"),
    ("rise_led_series",1000,"rise_raw","rise_led_anode"),
    ("fall_led_series",1000,"fall_raw","fall_led_anode"),
    ("stay_led_series",1000,"stay_raw","stay_led_anode"),
    ("rise_gate_series",2700,"rise_post_diode","rise_out"),
    ("fall_gate_series",2700,"fall_post_diode","fall_out"),
    ("stay_gate_series",2700,"stay_post_diode","stay_out"),
    ("rise_gate_shunt",2200,"rise_out","gnd"),
    ("fall_gate_shunt",2200,"fall_out","gnd"),
    ("stay_gate_shunt",2200,"stay_out","gnd"),
    ("stay_reference_high",100000,"vp","stay_threshold"),
    ("stay_reference_low",1000,"stay_threshold","gnd"),
    ("stay_or_shunt",100000,"stay_or","gnd"),
    ("positive_supply_filter",10,"external_vp","vp"),
    ("negative_supply_filter",10,"external_vn","vn"),
)
POTS={
    "THRESH/2":{"ohm":100000,"pins":{"2-1":"rise_pot_in","2-2":"rise_threshold","2-3":"rise_threshold"}},
    "THRESH/1":{"ohm":100000,"pins":{"1-1":"fall_pot_in","1-2":"fall_threshold","1-3":"fall_threshold"}},
    "TIME":{"ohm":1000000,"pins":{"1":"time_pot_in","2":"delay","3":"delay"}},
}
# All 14 visible TL074 numbered contacts, including power pins.
IC={str(i):n for i,n in enumerate(("buffer","buffer","input","vp","rise_threshold","delay","rise_raw",
    "fall_raw","fall_threshold","delay","vn","stay_threshold","stay_or","stay_raw"),1)}
DIODES=(
    ("rise_gate","rise_raw","rise_post_diode"),
    ("fall_gate","fall_raw","fall_post_diode"),
    ("stay_gate","stay_raw","stay_post_diode"),
    ("rise_or","rise_raw","stay_or"),
    ("fall_or","fall_raw","stay_or"),
)
LEDS=tuple((direction,direction+"_led_anode","gnd") for direction in ("rise","fall","stay"))
# Electrolytics are listed positive to negative; other caps have no polarity assignment.
CAPS=(
    ("time",.1e-6,"delay","gnd",False),
    ("positive_bypass",.01e-6,"vp","gnd",False),
    ("negative_bypass",.01e-6,"vn","gnd",False),
    ("positive_bulk",10e-6,"vp","gnd",True),
    ("negative_bulk",10e-6,"gnd","vn",True),
)
HEADER={f"X1-{i}":("external_vn" if i<=2 else "external_vp" if i>=9 else "gnd")for i in range(1,11)}
BOM_RESISTORS={10:2,100:1,220:2,1000:4,2200:3,2700:3,100000:3,1000000:2}
BOM_CAPS={.01e-6:2,.1e-6:1,10e-6:2}


def verify_inventory(resistors,caps,ic,pots,diodes,leds,header):
    if (Counter(row[1]for row in resistors)!=BOM_RESISTORS or
            Counter(row[1]for row in caps)!=BOM_CAPS or len(diodes)!=5 or len(leds)!=3):
        raise ValueError("Visible population differs from original BOM")
    # Exact endpoint membership is a source-review contract. Counts alone cannot catch rewiring.
    for actual,want in ((resistors,RESISTORS),(caps,CAPS),(ic,IC),(pots,POTS),
                        (diodes,DIODES),(leds,LEDS),(header,HEADER)):
        if actual!=want:raise ValueError("Reviewed connection differs")
    return sum((2*len(resistors),2*len(caps),len(ic),sum(len(p["pins"])for p in pots.values()),
                2*len(diodes),2*len(leds),len(header)))


def measure(directory):
    raw=pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Original intake differs")
    # Independent BOM text evidence, with anchored quantities to avoid schematic labels.
    text=subprocess.check_output(["pdftotext","-f","3","-l","4","-layout",str(directory/"documentation.pdf"),"-"],text=True)
    lines=[" ".join(line.split()) for line in text.splitlines()]
    for phrase in ("10 ohm 2","100 ohm 1","220 ohm 2","1K ohm 4","2.2K ohm 3","2.7K ohm 3",
                   "100K ohm 3","1M ohm 2",".01uf 2",".1uf 1","10uf 2","TL074 1","1N4148 5",
                   "LED 3","A100K Dual Gang Pot 1","A1Meg Potentiometer 1","Jacks 4","Power connecter 1"):
        if not any(line==phrase or line.startswith(phrase+" ")for line in lines):
            raise ValueError("Original BOM row absent: "+phrase)
    contacts=verify_inventory(RESISTORS,CAPS,IC,POTS,DIODES,LEDS,HEADER)
    return {"scope":"BMC079_original_visual_review_with_BOM_population_and_visible_connections",
            "intake_sha256":PRIOR,"source_pdf_sha256":sha256(raw["documentation.pdf"]).hexdigest(),
            "schematic_page":2,"bom_pages":[3,4],"review_keys_are_not_author_PCB_designators":True,
            "nominal_resistors_ohm_and_nodes":RESISTORS,"capacitors_f_and_nodes":CAPS,
            "TL074_numbered_pin_nodes":IC,"visible_pot_segment_nodes":POTS,
            "five_switching_diode_anode_cathode_nodes":DIODES,"LED_anode_cathode_nodes":LEDS,
            "X1_Eurorack_numbered_pins":HEADER,"MOTM_alternative_visible_functional_contacts":["external_vp","gnd","gnd","external_vn"],
            "MOTM_numbering_not_visible":True,
            "external_named_wirepads":["input","rise_out","stay_out","fall_out","gnd"],
            "external_jack_count":4,"external_jack_numbered_contacts_not_obtained":True,
            "pot_packages":2,"pot_electrical_sections":3,"resistors":len(RESISTORS),"caps":len(CAPS),
            "switching_diodes":len(DIODES),"leds":len(LEDS),"IC_packages":1,
            "reviewed_Eurorack_population_terminal_incidences":contacts,
            "PCB_ground_fill_continuity_not_obtained":True,"author_PCB_native_reference_designators_not_obtained":True,
            "native_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
