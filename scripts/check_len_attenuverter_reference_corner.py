"""Explicit fixed-corner diagnostic of the exact TI LM4040 model.

The unchanged original model refused IF in ngspice native and ps modes.
Evaluate only the exact constant IF branch for each declared TOL corner and
leave every other electrical statement unchanged. This is NOT original vendor
execution or physical reference qualification.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_reference import vendor_assets,observe,deck,CURRENTS,CORNERS,MODEL_SHA

EXPRESSION="R_R19       V+ FB_TEMP    {IF({TOL}==0,162223.6,IF({TOL}>0,161865.5, 162581.7 ))}"
BRANCHES={0:"162223.6",1:"161865.5",-1:"162581.7"}
PRIOR=ROOT/"database/source-revision-audits/len-attenuverter-reference-236.json"


def fixed_corner(model,tol):
    if type(tol) is not int or tol not in BRANCHES:raise ValueError("Require explicit declared TOL corner.")
    if model.count(EXPRESSION)!=1:raise ValueError("Exact original conditional record differs.")
    return model.replace(EXPRESSION,"R_R19 V+ FB_TEMP "+BRANCHES[tol])


def measure(pdf,archive):
    prior=json.loads(PRIOR.read_text())
    if (prior["model_member_sha256"]!=MODEL_SHA or prior["native_attempt"]["status"]!="refused"
            or prior["explicit_ps_compatibility_attempt"]["status"]!="refused"):
        raise ValueError("Original model refusal/identity not established.")
    model=vendor_assets(pdf,archive)
    rows=[]
    for current in CURRENTS:
        for tol in CORNERS:
            for compatibility in (False,True):
                result=observe(deck(fixed_corner(model,tol),current,tol),compatibility)
                row={"current_a":current,"model_TOL":tol,"explicit_ps_compatibility":compatibility,
                     "exact_selected_resistance_ohm":float(BRANCHES[tol]),"observation":result}
                if result["status"]=="observed":
                    v=result["values"]
                    row["current_matches_bench"]=abs(v["vtest#branch"]-current)<=1e-8
                    if current==100e-6:row["within_datasheet_B_initial_25C_100uA"]=abs(v["ref"]-5)<=.01
                rows.append(row)
    return {"scope":"exact_fixed_IF_corner_diagnostic_not_original_vendor_execution",
            "model_member_sha256":MODEL_SHA,"original_native_and_ps_refused":True,
            "electrical_change":"only select the exact original constant R_R19 IF branch at each fixed TOL value",
            "operating_points":rows,"observed_count":sum(v["observation"]["status"]=="observed" for v in rows),
            "original_vendor_model_qualified":False,"actual_reference_in_circuit_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--pdf",type=Path,required=True)
    p.add_argument("--archive",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.pdf,a.archive),indent=2,allow_nan=False))
