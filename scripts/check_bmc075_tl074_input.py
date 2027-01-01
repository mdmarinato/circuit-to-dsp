"""Separate translated TL074 input gain candidate, both documentary capacitors."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc075_input_branch import deck,reference,CAPS,FRACTIONS,SOURCE_R,FREQS
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc047_tl074_boundary import compare,DB_LIMIT,PHASE_LIMIT
from scripts.spice_decks import ac_responses

PRIOR="be46f0b85d6f35f903e6223ea965b722eff29276b354c0fa034ab2af21aa4a3d"
PROBES=("out","minus")


def candidate(model,cap,f,rs,rail):
    lines=[line for line in deck(cap,f,rs).splitlines()[1:]if line and line!=".end"and not line.startswith("Eamp")]
    return "\n".join([".netlist",*lines,f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                       "Xinput 0 minus vp vn out TL074",*model.strip().splitlines(),".end",""])


def measure(model_path):
    if sha256((ROOT/"database/source-revision-audits/bmc075-input-branch-737.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact documentary branches differ")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    conditions=list(itertools.product(CAPS,[f for f in FRACTIONS if f>0],SOURCE_R,(15.,12.)))
    values=ac_responses({str(i):candidate(model,*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(cap,f,rs,rail)in enumerate(conditions):
        for hz,actual in zip(FREQS,values[str(i)]):
            want=reference(cap,f,rs,hz)
            qual=compare(actual[0],want)
            rows.append({"feedback_cap_f":cap,"fraction":f,"source_resistance_ohm":rs,"rail_v":rail,"frequency_hz":hz,
                         "actual_out":[actual[0].real,actual[0].imag],"actual_minus":[actual[1].real,actual[1].imag],
                         "ideal_out":[want.real,want.imag],"comparison":qual,
                         "within_hypothetical_10v_guard":abs(want)<10,"pass":qual["pass"]and abs(want)<10})
    return {"scope":"BMC075_separate_translated_TL074_input_AC_with_both_documentary_caps",
            "prior_receipt_sha256":PRIOR,"model_sha256":TL074_SHA,
            "nominal_model_rail_v":15,"12v_is_extrapolation_diagnostic":True,
            "limits":{"gain_db":DB_LIMIT,"phase_deg":PHASE_LIMIT},
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "prior_21_ideal_numeric_refusals_retained":21,"prior_grounded_wiper_refusals_retained":32,
            "actual_fitted_feedback_cap_f":None,"original_POLY_engine_qualified":False,
            "actual_TL074_package_and_input_taper_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--model",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().model),sort_keys=True,separators=(",",":"),allow_nan=False))
