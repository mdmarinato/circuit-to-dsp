"""Translated TL074 comparator with source polarity diode/pulldown boundary."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc071_cd4001_candidate import TABLE
def deck(model,rail,diff,drop):
    threshold=rail/101
    return ["BMC071 translated TL074 source comparator conditional diode",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
            f"Vin plus 0 {threshold+diff:.17g}",f"Vth minus 0 {threshold:.17g}","Xcmp plus minus vp vn raw TL074",
            f"Bpull raw 0 I=max((v(raw)-{drop})/100000,0)",
            f"Blogic logic 0 V=max(v(raw)-{drop},0)",
            *model.strip().splitlines(),".op",".end"]
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for rail,diff,drop in itertools.product((10.,12.,15.),(-1.,-.01,-.001,.001,.01,1.),(.3,.7)):
        raw,logic=spice(deck(m,rail,diff,drop),("raw","logic"))
        cond=next((q for q in TABLE if q["vdd_v"]==rail),None)
        if cond is None:state="untabulated_12v"
        elif logic<=cond["VIL_max_v"]:state="low_candidate"
        elif logic>=cond["VIH_min_v"]:state="high_candidate"
        else:state="indeterminate_candidate"
        rows.append({"forced_supply_rail_v":rail,"differential_v":diff,"imposed_diode_drop_v":drop,
                     "candidate_raw_v":raw,"conditional_logic_v":logic,"raw_sign_match":raw*diff>0,
                     "candidate_logic_class":state,"table_logic_matches_command":None if cond is None else state==("high_candidate"if diff>0 else "low_candidate"),
                     "candidate_abs_voltage_outside":logic<-.5 or logic>rail+.5})
    return {"scope":"BMC071_translated_TL074_and_conditional_diode_pull_down_against_tabulated_CD4001_thresholds",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"raw_sign_matches":sum(q["raw_sign_match"]for q in rows),
            "table_logic_matches":sum(q["table_logic_matches_command"]is True for q in rows),
            "table_logic_refusals":sum(q["table_logic_matches_command"]is False for q in rows),
            "untabulated_12v_cases":sum(q["table_logic_matches_command"]is None for q in rows),
            "abs_voltage_refusals":sum(q["candidate_abs_voltage_outside"]for q in rows),
            "native_POLY_engine_qualified":False,"non_15v_extrapolation_diagnostic":True,
            "actual_diode_IV_CMOS_input_protection_comparator_delay_and_fitted_devices_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
