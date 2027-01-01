"""TI CD4066B candidate role and control-domain check; not installed part."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc050_visible_connectivity import SWITCH
DATASHEET_SHA="fa9d767c96a509b8d2a25086fcc93d5ddae3b4e90e6a3f889089c788776520bd"
TRIGGER_SHA="f88da5d91d0d4c1f6758461fcf5e7c60ad5c7b924e5c9433d5d6ad56ae375aa3"
CANDIDATE={"1":"A_signal","2":"A_signal","3":"B_signal","4":"B_signal","5":"B_control","6":"C_control",
           "7":"VSS","8":"C_signal","9":"C_signal","10":"D_signal","11":"D_signal","12":"D_control","13":"A_control","14":"VDD"}
def measure(directory):
    p=Path(directory)/"cd4066b-ti.pdf"
    if sha256(p.read_bytes()).hexdigest()!=DATASHEET_SHA:raise ValueError("Candidate document differs")
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
    for phrase in ("REVISED AUGUST 2024","VDD = 5V TA = 25°C 470 1050","TA = 125°C 1300","VDD = 5V 3.5","CONTROL C 6"):
        if phrase not in text:raise ValueError("Candidate text differs: "+phrase)
    raw=(ROOT/"database/source-revision-audits/bmc050-trigger-rc-942.json").read_bytes()
    if sha256(raw).hexdigest()!=TRIGGER_SHA:raise ValueError("Trigger source receipt differs")
    rows=[]
    for q in json.loads(raw)["rows"]:
        peak=q["positive_peak_v"];low=q["negative_peak_v"]
        rows.append({"rise_fall_frames":q["rise_fall_frames"],"hold_frames":q["hold_frames"],"forced_gate_amplitude_v":q["forced_gate_amplitude_v"],
                     "passive_peak_v":peak,"passive_release_min_v":low,"passive_peak_reaches_candidate_high_spec":peak>=3.5,
                     "passive_release_outside_candidate_recommended_control_domain":low<0 or low>5})
    return {"scope":"BMC050_TI_CD4066B_candidate_not_actual_orderable",
            "datasheet":{"url":"https://www.ti.com/lit/ds/symlink/cd4066b.pdf","sha256":DATASHEET_SHA,"revision":"SCHS051J August 2024"},
            "candidate_pin_roles":CANDIDATE,"visible_schematic_contact_roles":SWITCH,
            "unshown_candidate_functions_not_board_nets":{k:v for k,v in CANDIDATE.items()if k not in SWITCH},
            "candidate_5V":{"control_low_max_v":1.,"control_high_min_v":3.5,"recommended_control_interval_v":[0.,5.],
                            "peak_ron_25C_typ_ohm":470,"peak_ron_25C_max_ohm":1050,"peak_ron_125C_max_ohm":1300,
                            "advertised_125ohm_typ_is_15V_not_5V":True},
            "trigger_prior_sha256":TRIGGER_SHA,"rows":rows,
            "candidate_high_spec_reached":sum(q["passive_peak_reaches_candidate_high_spec"]for q in rows),
            "passive_release_outside_recommended":sum(q["passive_release_outside_candidate_recommended_control_domain"]for q in rows),
            "actual_board_pin_mapping_qualified":False,"actual_switch_threshold_timing_clamp_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
