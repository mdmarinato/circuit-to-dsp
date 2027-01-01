"""Translated TL074 comparator candidate; diode and switch controls not inferred."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="12376ac329ae74e45d553ef9dc8e665230038863c339a94a78aeebe36ddcf841"
RAILS=(12.,15.)
OFFSETS=(-.1,-.01,-.001,0.,.001,.01,.1)
LOADS=(10000.,100000.,1000000.)
ROLES=(("transfer",-12*11/481,-1),("reset_initiation",-12/481,1),("positive_window",12/101,-1))
PROBES=("out",)


def deck(model,threshold,sense,direction,rail,load):
    positive,negative=("sense","threshold")if direction>0 else("threshold","sense")
    return ["Candidate single-section comparator, forced sense and reference sources",
            f"Vthreshold threshold 0 {threshold:.17g}",f"Vsense sense 0 {sense:.17g}",
            f"Vp vp 0 {rail:.17g}",f"Vn vn 0 {-rail:.17g}",
            f"Xcomp {positive} {negative} vp vn out TL074",f"Rload out 0 {load:.17g}",
            *model.strip().splitlines(),".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc075_tl074_comparator","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"][0]


def measure(model_path):
    if sha256((ROOT/"database/source-revision-audits/bmc075-thresholds-736.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact threshold receipt differs")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for (role,nominal,direction),offset,rail,load in itertools.product(ROLES,OFFSETS,RAILS,LOADS):
        # Separate forced rail scenarios scale passive ladder voltage;
        # TL074 model nominal ±15 V, ±12 V extrapolation only.
        threshold=nominal*rail/12
        sense=threshold+offset
        row={"role":role,"rail_v":rail,"forced_threshold_v":threshold,"sense_offset_v":offset,"load_ohm":load}
        if offset==0:
            row["status"]="refused_equal_input_ideal_polarity_ambiguous"
        else:
            expected_high=direction*offset>0
            actual=run(deck(model,threshold,sense,direction,rail,load))
            row.update(status="conditional_candidate",expected_high=expected_high,actual_raw_output_v=actual,
                       polarity_pass=(actual>0 if expected_high else actual<0))
        rows.append(row)
    tested=[r for r in rows if r["status"]=="conditional_candidate"]
    return {"scope":"BMC075_translated_TL074_single_comparator_forced_reference_loads",
            "prior_receipt_sha256":PRIOR,"model_sha256":TL074_SHA,
            "nominal_model_rail_v":15,"12v_is_extrapolation_diagnostic":True,
            "rows":rows,"tested":len(tested),"polarity_passes":sum(r["polarity_pass"]for r in tested),
            "equal_input_refused":sum(r["status"]!="conditional_candidate"for r in rows),
            "actual_diode_control_pulse_and_CD4066_qualified":False,
            "original_POLY_engine_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");p.add_argument("--model",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:
        if a.model is None:p.error("--model required")
        print(json.dumps(measure(a.model),sort_keys=True,separators=(",",":"),allow_nan=False))
