"""Conditional translated TL074 rise/fall comparators with forced buffer and delay."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc079_threshold_offsets import CONFIGS,reference,deck as passive_deck
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1"
PROBES=("rise","fall","delay","orise","ofall")
FRACTIONS=((0.,0.),(.25,.75),(1.,1.))
BUFFERS=(-3.,0.,3.)
MARGIN=1e-3
NODE_LIMIT=1e-3


def deck(model,rail,rrail,buffer,fractions,delay,*,mutant=False):
    lines=passive_deck(rail,rrail,buffer,fractions)[:-2]
    lines.extend([f"Vdelay delay 0 {delay:.17g}",
                  ("Xrise delay rise" if mutant else "Xrise rise delay")+" vp vn orise TL074",
                  "Xfall delay fall vp vn ofall TL074",
                  "Rriseout orise 0 100k","Rfallout ofall 0 100k"])
    return lines+model.strip().splitlines()+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc079_direction_candidate","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)


def measure(model_path):
    if sha256((ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Source review differs")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for (rail,rrail),fractions,buffer in itertools.product(CONFIGS,FRACTIONS,BUFFERS):
        lo,hi=reference(rail,rrail,buffer,fractions)
        delays=(lo-.01,lo-MARGIN,lo,lo+MARGIN,(lo+hi)/2,hi-MARGIN,hi,hi+MARGIN,hi+.01)
        for delay in delays:
            row={"rail_v":rail,"rail_resistor_ohm":rrail,"electrical_fractions":fractions,
                 "forced_buffer_v":buffer,"forced_delay_v":delay,"ideal_thresholds_v":[lo,hi]}
            if delay in (lo,hi):
                row["status"]="refused_equal_ideal_threshold"
            else:
                expected=[lo>delay,delay>hi]
                result=run(deck(model,rail,rrail,buffer,fractions,delay))
                values=result["values"]
                err=max(abs(lo-values[0]),abs(hi-values[1]),abs(delay-values[2]))
                actual=[values[3]>0,values[4]>0]
                row.update(status="conditional_candidate",expected_high=expected,actual_high=actual,
                           actual=values,warnings=result["warnings"],node_error_v=err,
                           node_pass=err<=NODE_LIMIT,sign_pass=expected==actual,
                           pass_all=err<=NODE_LIMIT and expected==actual)
            rows.append(row)
    mutant=run(deck(model,12.,1000000.,0.,(.25,.75),-3.,mutant=True))["values"]
    if mutant[3]>=0:raise ValueError("Swapped RISE pins escaped")
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC079_translated_TL074_conditional_RISE_FALL_DC_with_forced_buffer_and_delay",
            "source_sha256":PRIOR,"model_sha256":TL074_SHA,"12v_is_extrapolation_diagnostic":True,
            "nominal_model_rail_v":15,"node_limit_v":NODE_LIMIT,"probe_order":PROBES,
            "tested":len(tested),"passes":sum(r["pass_all"]for r in tested),
            "sign_passes":sum(r["sign_pass"]for r in tested),
            "equal_threshold_refusals":len(rows)-len(tested),
            "wrong_rise_polarity_raw_v":mutant[3],"rows":rows,
            "original_POLY_engine_qualified":False,"actual_comparator_and_gate_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",action="store_true");p.add_argument("--model",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.model:
        print(json.dumps(measure(a.model),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("--model required")
