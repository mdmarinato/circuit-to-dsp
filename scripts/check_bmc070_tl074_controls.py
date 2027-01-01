"""Translated TL074 candidate on original two DC control amplifiers."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc070_length_cv import deck
LIMIT=.01
def candidate(model,rail,f,cv,g):
    d=deck(rail,f,cv,g)
    lines=[x for x in d[:-2] if not x.startswith(("Gamp","Ramp","Eamp"))]
    return lines+[f"Vnegative vn 0 {-rail}","Xfirst 0 minus1 vp vn inv TL074","Xsecond 0 minus2 vp vn th TL074",*model.strip().splitlines(),".op",".end"]
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    old=json.loads((ROOT/"database/source-revision-audits/bmc070-length-cv-1121.json").read_text())
    rows=[]
    for q in old["rows"]:
        rail=q["forced_positive_rail_v"];f=q["length_fraction_from_ground_end"];cv=q["imposed_external_cv_v"];g=q["cv_fraction_from_ground_end"]
        got=spice(candidate(m,rail,f,cv,g),("len","cvw","inv","th"))
        e=max(abs(a-b)for a,b in zip(got,q["ideal_v"]))
        rows.append({"rail_v":rail,"length_fraction_from_ground_end":f,"external_cv_v":cv,"cv_fraction_from_ground_end":g,
                     "candidate_v":got,"ideal_v":q["ideal_v"],"max_error_to_ideal_v":e,"ideal_match":e<=LIMIT,
                     "nonpositive_threshold_class_changed":(got[-1]<=0)!=(q["ideal_v"][-1]<=0),
                     "candidate_nonpositive":got[-1]<=0,"candidate_above_rail":got[-1]>=rail})
    return {"scope":"BMC070_translated_TL074_original_control_summing_amplifier_candidate",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"ideal_matches":sum(q["ideal_match"]for q in rows),
            "ideal_refusals":sum(not q["ideal_match"]for q in rows),"class_changes":sum(q["nonpositive_threshold_class_changed"]for q in rows),
            "limit_v":LIMIT,"native_POLY_engine_qualified":False,"12v_extrapolation_diagnostic":True,
            "actual_fitted_TL074_and_control_taper_shared_package_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
