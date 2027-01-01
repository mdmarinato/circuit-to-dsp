"""Translated exact TI candidate rectifier sections within a conditional graph segment."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc097_bounded_diode_branch import deck,run,GRAPH
from scripts.check_len_mixer2_detector_evidence import diode_graph

PRIOR="76565be94945656c59620b60d12c805513009af8f3c3bacc7d263ba03ee60e55"
# Separate candidate guard from prior ideal numerical tolerance; do not
# change the original bounded graph interpolation or omitted-domain policy.
V_LIMIT=.001
I_LIMIT=.1e-6
SEGMENT_LIMIT=1e-11


def candidate_deck(model,device,rail,row,graph):
    lines=deck(row["desired_sign"],row["input_v"],row["source_resistance_ohm"],
               row["load_ohm"],graph,row)
    lines=[line for line in lines[:-2]if not line.startswith("Eamp")]
    return lines+[f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",f"Xrect 0 minus vp vn raw {device}",
                  *model.strip().splitlines(),".op",".end"]


def measure(directory,diode):
    raw=(ROOT/"database/source-revision-audits/bmc097-bounded-diode-729.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior bounded receipt differs")
    graph=diode_graph(diode)
    graw=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(graw).hexdigest()!=GRAPH or graph!=json.loads(graw)["diode_family_typical_low_current_graph"]:
        raise ValueError("Exact graph differs")
    models={name:translate_linear_poly(model_bytes(directory/f"{name}.301",digest))
            for name,digest in(("TL072",TL072_SHA),("TL074",TL074_SHA))}
    prior=json.loads(raw);rows=[]
    for row,(device,model),rail in itertools.product(
            [r for r in prior["rows"]if r.get("numeric_pass")is True],models.items(),(15.,12.)):
        wanted=row["expected"]
        actual=run(candidate_deck(model,device,rail,row,graph))
        lo,hi=graph[row["segment"]:row["segment"]+2]
        segment_ok=lo["current_a"]-SEGMENT_LIMIT<=actual[-1]<=hi["current_a"]+SEGMENT_LIMIT
        voltage_error=abs(actual[3]-wanted[3])
        current_error=abs(actual[-1]-wanted[-1])
        rows.append({"device":device,"rail_v":rail,"desired_sign":row["desired_sign"],
                     "input_v":row["input_v"],"source_resistance_ohm":row["source_resistance_ohm"],
                     "load_ohm":row["load_ohm"],"selected_segment":row["segment"],"branch":row["status"],
                     "expected":wanted,"actual":actual,"within_graph_segment":segment_ok,
                     "output_error_v":voltage_error,"current_error_a":current_error,
                     "pass":segment_ok and voltage_error<=V_LIMIT and current_error<=I_LIMIT})
    return {"scope":"BMC097_separate_translated_TL072_TL074_candidate_forced_diode_segments",
            "prior_receipt_sha256":PRIOR,"model_sha256":{"TL072":TL072_SHA,"TL074":TL074_SHA},
            "nominal_rail_v":15,"12v_is_extrapolation_diagnostic":True,
            "voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,"segment_tolerance_a":SEGMENT_LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "out_of_segment_refusals":sum(not r["within_graph_segment"]for r in rows),
            "prior_below_above_zero_refusals_retained":prior["below_domain_refused"]+prior["above_domain_refused"]+prior["zero_refused"],
            "original_POLY_native_engine_qualified":False,"actual_diode_switching_and_device_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
