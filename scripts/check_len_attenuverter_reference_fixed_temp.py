"""Exact fixed-25 C diagnostic normalization of the pinned reference macro.

Prior original IF and exact fixed-corner attempts remain refused. This
variant removes only five explicitly zero capacitor temperature coefficients,
which are inert at fixed temperature. No component value, active statement
or temperature dependence is invented. This is not original vendor execution.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_reference import vendor_assets,observe,deck,CURRENTS,CORNERS,MODEL_SHA
from scripts.check_len_attenuverter_reference_corner import fixed_corner,BRANCHES

CAPS=("C_Cstart         V- START  400nF",
      "C_C3         N03098 N01136  3pF",
      "C_Cx         V- N01136  1pF",
      "C_C2         VC_Q3 N02514  6pF",
      "C_C1         VC_Q2 N03098  3pF")
PRIOR=ROOT/"database/source-revision-audits/len-attenuverter-reference-corner-237.json"


def normalize(model,tol):
    text=fixed_corner(model,tol)
    for cap in CAPS:
        original=cap+"  TC=0,0"
        if text.count(original)!=1:raise ValueError("Exact zero capacitor TC record differs.")
        text=text.replace(original,cap)
    if any(line.startswith("C") and "TC=" in line for line in text.splitlines()):
        raise ValueError("Unexpected capacitor temperature annotation.")
    return text


def measure(pdf,archive):
    prior=json.loads(PRIOR.read_text())
    if prior["model_member_sha256"]!=MODEL_SHA or prior["observed_count"]!=0:
        raise ValueError("Previous exact corner refusal not established.")
    model=vendor_assets(pdf,archive);rows=[]
    for current in CURRENTS:
        for tol in CORNERS:
            m=normalize(model,tol)
            result=observe(deck(m,current,tol),False)
            row={"current_a":current,"model_TOL":tol,"exact_selected_resistance_ohm":float(BRANCHES[tol]),"observation":result}
            if result["status"]=="observed":
                v=result["values"]
                row["current_matches_bench"]=abs(v["vtest#branch"]-current)<=1e-8
                if current==100e-6:row["within_datasheet_B_initial_25C_100uA"]=abs(v["ref"]-5)<=.01
            rows.append(row)
    # Compare DC results against the datasheet's separate initial tolerance
    # and pulse load-regulation limits as diagnostic screens, not identical
    # physical test conditions or operating qualification.
    by={(v["current_a"],v["model_TOL"]):v for v in rows}
    for row in rows:
        if row["observation"]["status"]!="observed":continue
        tol=row["model_TOL"];current=row["current_a"]
        initial=by[(100e-6,tol)]
        baseline=by[(100e-6 if current<=.001 else .001,tol)]
        if initial["observation"]["status"]!="observed" or baseline["observation"]["status"]!="observed":continue
        v=row["observation"]["values"]["ref"]
        delta=abs(v-baseline["observation"]["values"]["ref"])
        lim=.001 if current<=.001 else .008
        row.update(initial_corner_matches_datasheet_B=initial["within_datasheet_B_initial_25C_100uA"],
                   DC_delta_vs_baseline_v=delta,datasheet_pulse_delta_limit_v=lim,
                   DC_delta_within_pulse_limit_diagnostic=delta<=lim,
                   diagnostic_consistent=bool(row["current_matches_bench"] and initial["within_datasheet_B_initial_25C_100uA"] and delta<=lim))
    return {"scope":"fixed_25C_zero_cap_TC_normalization_diagnostic_only","model_member_sha256":MODEL_SHA,
            "original_native_ps_and_constant_IF_attempts_refused":True,"zero_capacitor_annotations_removed":len(CAPS),
            "temperature_c":25,"operating_points":rows,"observed_count":sum(v["observation"]["status"]=="observed" for v in rows),
            "actual_reference_in_circuit_qualified":False,"original_vendor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pdf",type=Path,required=True)
    p.add_argument("--archive",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.pdf,a.archive),indent=2,allow_nan=False))
