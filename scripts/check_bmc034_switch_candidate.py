"""Pinned DG202B improved-family candidate, never substituted for source DG202CJN."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc034_visible_connectivity import DG202_VISIBLE,DG202_PROSE_ONLY
DATASHEET_SHA="5f90ed3fbc6dd9b12fc8d051b83460d2fadc06b18629406e07c69dc581d8e27b"
ROLES={"1":"IN1","2":"D1","3":"S1","4":"V-","5":"GND","6":"S4","7":"D4","8":"IN4",
       "9":"IN3","10":"D3","11":"S3","12":"NC","13":"V+","14":"S2","15":"D2","16":"IN2"}
def measure(directory):
    p=Path(directory)/"dg202b-vishay.pdf"
    if sha256(p.read_bytes()).hexdigest()!=DATASHEET_SHA:raise ValueError("Candidate source differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
    for phrase in ("E26-0496-Rev. B, 21-Sep-2026","normally open switch. (see Truth Table.)","0 ON OFF","1 OFF ON","Logic “0” ≤ 0.8 V","Logic “1” ≥ 2.4 V"):
        if phrase not in s:raise ValueError("Candidate text differs: "+phrase)
    prior=(ROOT/"database/source-revision-audits/bmc034-schmitt-boundary-963.json").read_bytes()
    r=json.loads(prior)
    timings=[]
    for rail in (12.,15.):
        q=next(q for q in r["rows"]if q["nominal_supply_v"]==rail)
        half=q["ideal_symmetric_period_s_not_measured"]/2
        timings.append({"nominal_supply_v":rail,"hypothetical_half_period_ns":half*1e9,
                        "candidate_15V_max_turn_on_ns":300,"candidate_15V_max_turn_off_ns":200,
                        "ideal_half_period_below_candidate_15V_max_on":half*1e9<300,
                        "candidate_fixture_supply_matches_nominal":rail==15.})
    return {"scope":"BMC034_DG202B_improved_family_candidate_pin_roles_and_conditional_timing_budget",
            "candidate_datasheet":{"url":"https://www.vishay.com/docs/61554/dg201b.pdf","sha256":DATASHEET_SHA,
                                   "revision":"E26-0496 Rev B 21-Sep-2026","device":"DG202B not DG202CJN"},
            "candidate_pin_roles":ROLES,"visible_board_roles":DG202_VISIBLE,"prose_control_roles":DG202_PROSE_ONLY,
            "unshown_candidate_pin_functions_not_board_nets":{k:v for k,v in ROLES.items()if k not in DG202_VISIBLE and k not in DG202_PROSE_ONLY},
            "candidate_parameters_at_15V":{"normally_open":True,"low_max_v":.8,"high_min_v":2.4,
                "Ron_room_typ_ohm":45,"Ron_room_max_ohm":85,"Ron_full_max_ohm":100,
                "turn_on_room_typ_ns":120,"turn_on_room_max_ns":300,"turn_off_room_typ_ns":65,"turn_off_room_max_ns":200},
            "prior_schmitt_sha256":sha256(prior).hexdigest(),"timings":timings,
            "original_DG202CJN_document_retrieval":"manufacturer_URL_503_and_distributor_mirror_503",
            "actual_installed_DG202CJN_and_real_clock_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
