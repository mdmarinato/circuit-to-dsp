"""Translated TL074 candidate in open-loop static fixture with forced load ports."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc059_mix_states import SCENARIOS
from scripts.check_bmc059_visible_connectivity import GROUPS
LOADS={"outer":(200000,470000,750000),"third":(470000,750000),"other":(750000,)}
COMMON=(-5.,0.,5.)
DIFF=(-1.,-.01,-.001,.001,.01,1.)
LIMIT=.01
PROBES=("out",)
def deck(model,scenario,load,cm,diff):
    rail=scenario[0]
    lines=["BMC059 translated candidate open loop static",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
           f"Vin plus 0 {cm+diff/2:.17g}",f"Vth minus 0 {cm-diff/2:.17g}",
           "Xamp plus minus vp vn out TL074"]
    for i,r in enumerate(load):lines.append(f"Rload{i} out 0 {r}")
    return lines+model.strip().splitlines()+[".op",".end"]
def measure(tl074):
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for scenario,(group,load),cm,diff in itertools.product(SCENARIOS,LOADS.items(),COMMON,DIFF):
        out=spice(deck(model,scenario,load,cm,diff),PROBES)[0]
        target=scenario[3]if diff>0 else scenario[2]
        err=abs(out-target)
        rows.append({"forced_rail_v":scenario[0],"load_group":group,"imposed_virtual_loads_ohm":load,"common_mode_v":cm,
                     "differential_v":diff,"actual_candidate_output_v":out,"prior_imposed_output_v":target,
                     "error_to_prior_imposed_v":err,"sign_matches":out*diff>0,
                     "prior_imposed_level_matches":err<=LIMIT})
    return {"scope":"BMC059_translated_TL074_open_loop_DC_candidate_with_forced_virtual_load_ports",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"sign_matches":sum(q["sign_matches"]for q in rows),
            "prior_imposed_level_matches":sum(q["prior_imposed_level_matches"]for q in rows),
            "prior_imposed_level_refusals":sum(not q["prior_imposed_level_matches"]for q in rows),
            "prior_imposed_level_limit_v":LIMIT,"native_POLY_engine_qualified":False,"12V_extrapolation_diagnostic":True,
            "actual_comparator_overload_recovery_slew_and_shared_package_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
