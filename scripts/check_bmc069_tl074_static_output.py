"""Translated TL074 open-loop DC candidate with conditional source diode loads."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc069_output_load import ref
LIMIT=.01
def deck(model,rail,sign,diff,load,drop,led):
    th=sign*rail/101
    if sign==1:plus,minus=th+diff,th
    else:plus,minus=th,th-diff
    bottom=2200 if load is None else 1/(1/2200+1/load)
    return ["BMC069 translated TL074 static conditional diode loading",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
            f"Vi plus 0 {plus:.17g}",f"Vref minus 0 {minus:.17g}","Xamp plus minus vp vn raw TL074",
            f"Bsignal raw 0 I=max((v(raw)-{drop})/{2700+bottom:.17g},0)",
            f"Bled raw 0 I=max((v(raw)-{led})/1000,0)",
            f"Bterminal terminal 0 V=max(v(raw)-{drop},0)*{bottom/(2700+bottom):.17g}",
            *model.strip().splitlines(),".op",".end"]
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for rail,sign,diff,load in itertools.product((12.,15.),(-1,1),(-1.,-.01,-.001,.001,.01,1.),(None,10000.,100000.)):
        drop=.7;led=1.7
        raw,out=spice(deck(m,rail,sign,diff,load,drop,led),("raw","terminal"))
        reference=ref(rail if diff>0 else -rail,drop,led,load)[0]
        err=abs(out-reference)
        rows.append({"forced_rail_v":rail,"threshold_side":sign,"differential_v":diff,"imposed_load_ohm":load,"imposed_signal_drop_v":drop,"imposed_LED_drop_v":led,
                     "candidate_raw_v":raw,"candidate_terminal_v":out,"rail_forced_terminal_v":reference,
                     "rail_forced_terminal_error_v":err,"raw_sign_matches":raw*diff>0,"rail_forced_terminal_matches":err<=LIMIT,
                     "nominal_5v_on_matches":diff<0 or abs(out-5)<=LIMIT})
    return {"scope":"BMC069_pinned_translated_TL074_open_loop_static_candidate_with_conditional_output_branch_loads",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"raw_sign_matches":sum(q["raw_sign_matches"]for q in rows),
            "rail_forced_terminal_matches":sum(q["rail_forced_terminal_matches"]for q in rows),
            "rail_forced_terminal_refusals":sum(not q["rail_forced_terminal_matches"]for q in rows),
            "on_nominal_5v_refusals":sum(not q["nominal_5v_on_matches"]for q in rows),"limit_v":LIMIT,
            "native_POLY_engine_qualified":False,"candidate_12v_extrapolation_diagnostic":True,
            "actual_fitted_diode_and_TL074_overload_recovery_shared_package_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
