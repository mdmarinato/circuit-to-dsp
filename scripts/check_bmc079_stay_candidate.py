"""Conditional forced diode-OR input and translated TL074 STAY comparator."""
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

PRIOR="140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1"
RAILS=(12.,15.)
LOADS=(10000.,100000.)
PROBES=("or","threshold","out")
LIMIT=1e-8


def drives(rail):
    threshold=rail/101
    return (0.,.05,threshold-.001,threshold,threshold+.001,1.,rail-.5)


def deck(model,rail,rise,fall,load,*,mutant=False):
    imposed=max(rise,fall)
    lines=["Conditional BMC079 OR node and STAY candidate",
           f"Vp vp 0 {rail:.17g}",f"Vn vn 0 {-rail:.17g}",
           "Rref vp threshold 100k","Rreflo threshold 0 1k","Rpull or 0 100k"]
    if imposed>0:
        lines.append(f"Vpost or 0 {imposed:.17g}")
    # Highest delivered voltage is imposed, not a simulated forward/reverse diode.
    pins="or threshold"if mutant else"threshold or"
    return lines+[f"Xstay {pins} vp vn out TL074",f"Rload out 0 {load:.17g}",
                  *model.strip().splitlines(),".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc079_stay_candidate","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure(model_path):
    if sha256((ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source review differs")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for rail,load in itertools.product(RAILS,LOADS):
        threshold=rail/101
        for rise,fall in itertools.product(drives(rail),repeat=2):
            imposed=max(rise,fall)
            row={"rail_v":rail,"load_ohm":load,"forced_post_diode_rise_v":rise,
                 "forced_post_diode_fall_v":fall,"ideal_threshold_v":threshold}
            if imposed==threshold:
                row["status"]="refused_equal_ideal_threshold"
            else:
                expected=imposed<threshold
                a=run(deck(model,rail,rise,fall,load))
                numeric=abs(a[0]-imposed)<=LIMIT and abs(a[1]-threshold)<=.001
                # Threshold itself is loaded by the candidate opamp's input; keep
                # its separate voltage comparison instead of silently forcing it.
                row.update(status="conditional_candidate",expected_stay_high=expected,actual=a,
                           passive_node_pass=bool(numeric),polarity_pass=(a[-1]>0 if expected else a[-1]<0),
                           pass_all=bool(numeric and (a[-1]>0 if expected else a[-1]<0)))
            rows.append(row)
    actual=run(deck(model,12.,0.,0.,100000.,mutant=True))
    if actual[-1]>=0:raise ValueError("Wrong comparator polarity escaped")
    tested=[r for r in rows if"pass_all"in r]
    return {"scope":"BMC079_forced_post_diode_OR_node_translated_STAY_candidate",
            "prior_receipt_sha256":PRIOR,"model_sha256":TL074_SHA,
            "nominal_model_rail_v":15,"12v_is_extrapolation_diagnostic":True,
            "threshold_loaded_limit_v":.001,"forced_or_limit_v":LIMIT,
            "rows":rows,"tested":len(tested),"passes":sum(r["pass_all"]for r in tested),
            "equality_refused":sum(r["status"]=="refused_equal_ideal_threshold"for r in rows),
            "wrong_comparator_polarity_raw_v":actual[-1],
            "original_POLY_engine_qualified":False,"actual_diode_OR_and_gate_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");p.add_argument("--model",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:
        if a.model is None:p.error("--model required")
        print(json.dumps(measure(a.model),sort_keys=True,separators=(",",":"),allow_nan=False))
