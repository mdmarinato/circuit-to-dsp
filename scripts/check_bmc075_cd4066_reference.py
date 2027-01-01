"""Candidate TI CD4066B pin and documented electrical boundaries, not fitted part."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc075_intake import pinned

PRIOR="59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689"
PDF_SHA="fa9d767c96a509b8d2a25086fcc93d5ddae3b4e90e6a3f889089c788776520bd"


def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact source review differs")
    pinned(directory)
    path=Path(directory)/"cd4066b.pdf"
    if path.is_symlink()or not path.is_file()or sha256(path.read_bytes()).hexdigest()!=PDF_SHA:
        raise ValueError("Require exact official candidate datasheet")
    text=subprocess.check_output(["pdftotext","-f","3","-l","8","-layout",str(path),"-"],text=True,timeout=30)
    flat=" ".join(text.split())
    for phrase in("Table 4-1. Pin Functions","SIG A IN/OUT 1","CONTROL A 13","CONTROL B 5",
                  "CONTROL C 6","CONTROL D 12","VSS 7","VDD 14",
                  "Power supply voltage differential 3 18 V",
                  "Source or drain continuous current (Sx, D) –10 10 mA",
                  "3V ≤ (VDD – VSS) ≤ 24V",
                  "VDD = 10V TA = 25°C 180 400",
                  "VDD = 15V TA = 25°C 125 240"):
        if phrase not in flat:raise ValueError("Exact candidate table differs: "+phrase)
    roles={"A":{"signal":[1,2],"control":13},"B":{"signal":[3,4],"control":5},
           "C":{"signal":[8,9],"control":6},"D":{"signal":[10,11],"control":12}}
    visual=json.loads(raw)["visible_switch_roles"]
    mapping={"transfer":"C","reset":"A","discharge_first":"B","discharge_second":"D"}
    for r in visual:
        role=roles[mapping[r["role"]]]
        if set(role["signal"])!=set(r["signal_pins"])or role["control"]!=r["control"]:
            raise ValueError("Candidate part mismatches original visible roles")
    return {"scope":"BMC075_candidate_TI_CD4066B_documentary_roles_and_limits",
            "prior_receipt_sha256":PRIOR,"datasheet_sha256":PDF_SHA,"datasheet_revision":"SCHS051J",
            "datasheet_url":"https://www.ti.com/lit/ds/symlink/cd4066b.pdf",
            "source_named_part":"CD4066N","candidate_part":"TI_CD4066B",
            "visible_roles_match":mapping,"candidate_switch_pins":roles,
            "candidate_supply_pins":{"VDD":14,"VSS":7},
            "datasheet_recommended_supply_table_v":[3,18],"datasheet_recommended_supply_footnote_v":[3,24],
            "absolute_supply_max_v":20,"recommended_continuous_signal_mA":10,
            "source_supply_v":[0,12],"candidate_signal_range_at_source_supply_v":[0,12],
            "control_high_min_at_5_10_15v":[3.5,7,11],
            "control_low_max_at_5_10_15v":[1,1,1],
            "ron_25c_10v_typ_max_ohm":[180,400],"ron_25c_15v_typ_max_ohm":[125,240],
            "ron_and_control_high_exact_12v_table_obtained":False,
            "actual_manufacturer_grade_qualified":False,"actual_CD4066_behavior_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
