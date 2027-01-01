"""Pinned TI LM339 candidate conditions against source input boundary observations."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="5972d09ca206993f362c220f88998b9bb61e31737c990c09b99b1dd890d62513"
PINS={1:"OUT1",2:"OUT2",3:"VCC",4:"IN2–",5:"IN2+",6:"IN1–",7:"IN1+",8:"IN3–",9:"IN3+",10:"IN4–",11:"IN4+",12:"GND",13:"OUT4",14:"OUT3"}
def measure(pdf):
    if not pdf.is_file()or pdf.is_symlink()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate source differs")
    text=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True)
    start=text.index("Table 5-1. Pin Functions");table=text[start:text.index("Some manufacturers transpose",start)]
    for pin,role in PINS.items():
        r=next(l.split()for l in table.splitlines()if l.split()and l.split()[0]==role)
        i=2 if r[1]=="(1)"else 1
        if int(r[i])!=pin:raise ValueError("Candidate role differs")
    start=text.rindex("6.10 Electrical Characteristics for LMx39");s=" ".join(text[start:text.index("6.11 Electrical Characteristics",start)].split())
    for phrase in ("VCC – 1.5","VCC – 2","one input can exceed VCC","other input remains in the common-mode range",
                   "25°C 2 5","Full range 9","–400"):
        if phrase not in s:raise ValueError("Candidate table condition differs: "+phrase)
    prior=json.loads((ROOT/"database/source-revision-audits/bmc072-input-boundary-1145.json").read_text())
    rows=[]
    for q in prior["rows"]:
        vdd=q["forced_rail_v"];a,b=q["actual_v"]
        both25=all(0<=v<=vdd-1.5 for v in (a,b));bothfull=all(0<=v<=vdd-2 for v in (a,b))
        one=any(0<=v<=vdd-2 for v in (a,b))
        rows.append({"forced_rail_v":vdd,"sense_v":a,"threshold_v":b,"both_in_25c_common_mode":both25,
                     "both_in_full_temp_common_mode":bothfull,"one_input_in_full_temp_common_mode":one,
                     "above_rail_with_other_in_range":max(a,b)>vdd and one,
                     "within_25c_offset_magnitude":abs(a-b)<=.005,"within_full_temp_offset_magnitude":abs(a-b)<=.009})
    return {"scope":"BMC072_original_LM339N_candidate_pin_table_and_conditional_common_mode_offset_boundary",
            "candidate_pdf_sha256":SHA,"candidate_pins":PINS,"candidate_25c_offset_max_v":.005,"candidate_full_temp_offset_max_v":.009,
            "candidate_25c_common_mode_upper_below_vcc_v":1.5,"candidate_full_temp_common_mode_upper_below_vcc_v":2.,
            "candidate_one_input_can_exceed_vcc_if_other_in_range":True,"candidate_full_temp_input_bias_limit_magnitude_a":4e-7,
            "rows":rows,"outside_both_25c_count":sum(not q["both_in_25c_common_mode"]for q in rows),
            "outside_both_full_temp_count":sum(not q["both_in_full_temp_common_mode"]for q in rows),
            "neither_input_in_range_count":sum(not q["one_input_in_full_temp_common_mode"]for q in rows),
            "above_rail_with_other_in_range_count":sum(q["above_rail_with_other_in_range"]for q in rows),
            "within_offset_25c_count":sum(q["within_25c_offset_magnitude"]for q in rows),
            "within_offset_full_temp_count":sum(q["within_full_temp_offset_magnitude"]for q in rows),
            "actual_input_bias_offset_loaded_supply_and_propagation_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
