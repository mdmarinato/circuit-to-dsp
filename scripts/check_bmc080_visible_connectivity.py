"""Visual review of all schematic populations with explicit source discrepancies."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc080_intake import pinned

PRIOR="eacc80c624d06c63cdc3652579d7ebcca868925e9df9b66cf7a8073485ee3ec1"
# Review identifiers only: the PDF does not provide native PCB reference designators.
RESISTORS=(
 ("input_series",100000,"in","input_cap_left"),
 ("left_bias_upper",10000,"vp","base_l"),("right_bias_upper",10000,"vp","base_r"),
 ("left_bias_lower",1000,"base_l","shared_bias"),("right_bias_lower",1000,"base_r","shared_bias"),
 ("shared_bias",2200,"shared_bias","gnd"),("emitter_series",1000,"diff_emitters","sink_collector"),
 ("left_readout",10000,"left_coupled","amp_minus"),("right_readout",10000,"right_coupled","amp_plus"),
 ("readout_feedback",470000,"amp_out","amp_minus"),("readout_ref",470000,"amp_plus","gnd"),
 ("output_series",1000,"amp_out","out"),("resonance_series",6800,"amp_out","res_top"),
 ("cutoff",100000,"cutoff_wiper","cutoff_sum"),("ccv",47000,"ccv_wiper","cutoff_sum"),
 ("cv2",100000,"cv2","cutoff_sum"),("trim",100000,"trim_wiper","cutoff_sum"),
 ("negative_offset",150000,"cutoff_sum","vn"),("pnp_base_shunt",1000,"cutoff_sum","gnd"),
 ("sink_base_feed",10000,"vp","sink_base"),("positive_filter",10,"external_vp","vp"),
 ("negative_filter",10,"external_vn","vn"),
)
# 7 series diodes on each side. Three above top cross-cap; three between the
# four cross-caps; seventh below bottom cross-cap to collector.
DIODES=tuple((f"{side}{i}",a,b)for side in ("l","r")
             for i,(a,b)in enumerate(zip(["vp",f"{side}_d1",f"{side}_d2",*[f"{side}_stage{j}"for j in range(1,5)]],
                    [f"{side}_d1",f"{side}_d2",*[f"{side}_stage{j}"for j in range(1,5)],f"collector_{side}"]),1))
CAPS=tuple((f"ladder{j}",.1e-6,f"l_stage{j}",f"r_stage{j}",False)for j in range(1,5))+(
 ("input",10e-6,"base_l","input_cap_left",True),
 ("left_readout",10e-6,"l_stage1","left_coupled",True),
 ("right_readout",10e-6,"r_stage1","right_coupled",True),
 ("resonance",10e-6,"base_r","res_return",True),
 ("shared_bias",10e-6,"shared_bias","gnd",True),
 ("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True),
 ("positive_bypass",.1e-6,"vp","gnd",False),("negative_bypass",.1e-6,"vn","gnd",False),
)
POTS={
 "cutoff":{"type":"B100K","pins":{"1":"vn","2":"cutoff_wiper","3":"vp"}},
 "ccv":{"type":"A100K","pins":{"1":"gnd","2":"ccv_wiper","3":"cv1"}},
 "resonance":{"type":"A50K","pins":{"1":"res_return","2":"res_return","3":"res_top"}},
 "trim":{"type":"100K","functional_contacts":{"lower":"vn","wiper":"trim_wiper","upper":"vp"}}
}
# Logical transistor emitter/base/collector contacts from symbols, NOT numbered TO-92 pins.
BJTS={
 "left":{"type":"2N3904","E":"diff_emitters","B":"base_l","C":"collector_l"},
 "right":{"type":"2N3904","E":"diff_emitters","B":"base_r","C":"collector_r"},
 "sink":{"type":"2N3904","E":"gnd","B":"sink_base","C":"sink_collector"},
 "control":{"type":"2N3906","E":"sink_base","B":"cutoff_sum","C":"gnd"},
}
IC={"1":None,"2":"amp_minus","3":"amp_plus","4":"vn","5":None,"6":"amp_out","7":"vp","8":None}
HEADER={f"X1-{i}":("external_vn"if i<=2 else"external_vp"if i>=9 else"gnd")for i in range(1,11)}
BOM_RESISTORS={10:2,1000:5,2200:1,6800:1,10000:5,47000:1,100000:4,150000:1,470000:2}
BOM_CAPS={.01e-6:2,.1e-6:4,10e-6:7}


def verify_inventory(resistors,diodes,caps,pots,bjts,ic,header):
    if Counter(x[1]for x in resistors)!=BOM_RESISTORS or len(diodes)!=14 or len(caps)!=13:
        raise ValueError("Population differs")
    # Schematic and BOM capacitance counts differ by substitution of the two
    # specific rail-bypass components, not by adding/removing components.
    bom_caps=Counter(.01e-6 if row[0] in ("positive_bypass","negative_bypass")else row[1]for row in caps)
    if bom_caps!=BOM_CAPS:raise ValueError("BOM capacitor discrepancy differs")
    for actual,want in ((resistors,RESISTORS),(diodes,DIODES),(caps,CAPS),(pots,POTS),(bjts,BJTS),(ic,IC),(header,HEADER)):
        if actual!=want:raise ValueError("Reviewed endpoint contract differs")
    return 2*len(resistors)+2*len(diodes)+2*len(caps)+3*len(pots)+3*len(bjts)+len(ic)+len(header)


def measure(directory):
    raw=pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Intake differs")
    text=subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(directory/"documentation.pdf"),"-"],text=True)
    lines=[" ".join(line.split()).lower()for line in text.splitlines()]
    for phrase in ("10 ohm 2","1k ohm 5","2.2k ohm 1","6.8k ohm 1","10k ohm 5","47k ohm 1",
                   "100k ohm 4","150k ohm 1","470k ohm 2",".01uf 2",".1uf 4","10uf 7","tl071 1",
                   "1n4148 14","2n3904 3","2n3906 1","a50k potentiometer 1","a100k potentiometer 1",
                   "b100k potentiometer 1","100k trimpot 1","jacks 4","power connecter 1"):
        if not any(line==phrase or line.startswith(phrase+" ")for line in lines):raise ValueError("Source BOM row absent: "+phrase)
    incidence=verify_inventory(RESISTORS,DIODES,CAPS,POTS,BJTS,IC,HEADER)
    return {"scope":"BMC080_source_visual_component_and_logical_terminal_review",
            "source_sha256":sha256(raw["documentation.pdf"]).hexdigest(),"intake_sha256":PRIOR,
            "schematic_page":3,"bom_page":5,"review_keys_are_not_native_PCB_designators":True,
            "resistors":RESISTORS,"series_diode_anode_cathode_nodes":DIODES,"schematic_cap_nodes":CAPS,
            "alternate_BOM_bypass_f_each":.01e-6,"actual_fitted_bypass_f_each":None,
            "pots":POTS,"BJT_logical_symbol_contacts":BJTS,"TL071_visible_pins":IC,"X1_Eurorack_pins":HEADER,
            "component_counts":{"resistors":len(RESISTORS),"diodes":len(DIODES),"caps":len(CAPS),
                                "pots":len(POTS),"BJTs":len(BJTS),"opamps":1},
            "reviewed_terminal_incidences_with_Eurorack":incidence,"explicit_open_opamp_pins":["1","5","8"],
            "MOTM_alternative_functional_contacts":["external_vp","gnd","gnd","external_vn"],
            "external_wirepads":["in","cv1","cv2","out","gnd"],
            "unknown_numbering":["native TO-92 contacts","trim contacts","off-panel jack contacts","MOTM remaining contact numbers"],
            "native_PCB_ground_fill_continuity_qualified":False,"native_pin_net_export_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
