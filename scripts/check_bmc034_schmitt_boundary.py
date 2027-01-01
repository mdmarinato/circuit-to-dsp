"""Forced square and triangle voltages; no unverified oscillator frequency claim."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,LIMIT
DATASHEET_SHA="4808d38a43002299d420713630dd1c0f8ad2d148fa467005c17aff997a55d0f4"
PROFILES=((12.,2200.),(15.,3300.))
SQUARE=(-10.,-6.,-3.,3.,6.,10.)
OFFSETS=(-.1,0.,.1)
RINT=470.
CINT=1e-9
def measure(directory):
    p=Path(directory)/"lf347-ti.pdf"
    if sha256(p.read_bytes()).hexdigest()!=DATASHEET_SHA:raise ValueError("Candidate document differs")
    original=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
    if "REVISED DECEMBER 2026" not in original or "Slew rate at unity gain" not in original or "20V/μs (Typical)" not in original:raise ValueError("Candidate revision differs")
    rows=[]
    for (rail,feedback),square,offset in itertools.product(PROFILES,SQUARE,OFFSETS):
        trip=-square*1000/feedback
        triangle=trip+offset
        expected=(triangle/1000+square/feedback)/(1/1000+1/feedback)
        actual=spice(["BMC034 imposed Schmitt ports",f"Vs square 0 {square}",f"Vt triangle 0 {triangle:.17g}",
                      f"Rf square plus {feedback}","Rt triangle plus 1k",".op",".end"],("plus",))[0]
        slope=abs(square)/(RINT*CINT)/1e6
        period=4*RINT*CINT*1000/feedback
        err=abs(actual-expected)
        rows.append({"nominal_supply_v":rail,"schmitt_feedback_ohm":feedback,"imposed_square_v":square,"triangle_v":triangle,
                     "trip_v_from_imposed_square":trip,"offset_from_trip_v":offset,"expected_plus_v":expected,"actual_plus_v":actual,
                     "max_error_v":err,"pass":err<=LIMIT,"ideal_integrator_slope_v_per_us":slope,
                     "ideal_symmetric_period_s_not_measured":period,"above_candidate_typ_unity_gain_slew":slope>20,
                     "above_candidate_min_unity_gain_slew":slope>8})
    return {"scope":"BMC034_conditional_schmitt_resistor_node_and_ideal_integrator_slope_budget",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "candidate_datasheet":{"url":"https://www.ti.com/lit/ds/symlink/lf347.pdf","sha256":DATASHEET_SHA,
                "revision":"SLOS013D December 2026","unity_gain_slew_min_v_per_us":8,"unity_gain_slew_typ_v_per_us":20,
                "fixture":"15 V rails, 25 C, 2k load, 20pF, 10V input"},
            "above_candidate_typ_count":sum(q["above_candidate_typ_unity_gain_slew"]for q in rows),
            "actual_2015_or_2022_orderable_and_oscillator_frequency_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
