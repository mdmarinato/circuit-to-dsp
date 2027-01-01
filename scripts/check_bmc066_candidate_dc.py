"""BMC066 translated TL072 candidate DC and necessary rail refusals."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_bmc066_six_outputs import deck,reference,run,MASKS,LOADS
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
RAILS=(12.,15.)
DRIVES=((-5.,5.),(9.,-9.),(11.5,-11.5),(14.5,-14.5))
LOAD_CASES=(((0.,0.),LOADS[0]),((10000.,2000.),LOADS[1]))
LIMIT=.01
def candidate(rail,mask,drive,rs,loads,model):
    lines=["BMC066 translated candidate supply forced",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}"]
    for line in deck(mask,drive,rs,loads)[1:-2]:
        a=line.split()
        if a[0].startswith("Ebuf"):
            name,out,_,pos,neg,_=a;lines.append(f"X{name[1:]} {pos} {neg} vp vn {out} TL072")
        else:lines.append(line)
    return [*lines,*model.strip().splitlines(),".op",".end"]
def measure(directory,model_file):
    d=pinned(directory);model=translate_linear_poly(model_bytes(model_file,TL072_SHA));rows=[]
    for rail,mask,drive,(rs,loads)in itertools.product(RAILS,MASKS,DRIVES,LOAD_CASES):
        want=reference(mask,drive,rs,loads)
        row={"forced_rail_v":rail,"patched_inputs":mask,"forced_input_v":drive,"source_ohm":rs,"output_loads_ohm":loads,
             "ideal_input_and_buffer_peaks_v":want[:4]}
        if any(abs(v)>=rail for v in want[:4]):row.update(status="refused_necessary_rail_bound")
        else:
            actual=run(candidate(rail,mask,drive,rs,loads,model));err=max(abs(a-w)for a,w in zip(actual,want))
            row.update(status="conditional_translated_candidate",expected=want,actual=actual,max_error_v=err,pass_all=err<=LIMIT)
        rows.append(row)
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC066_conditional_translated_TL072_DC_six_outputs_and_necessary_rail_bound",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"candidate_model_sha256":TL072_SHA,"rows":rows,"tested":len(tested),
            "passes":sum(q["pass_all"]for q in tested),"rail_refusals":len(rows)-len(tested),"limit_v":LIMIT,
            "native_POLY_engine_qualified":False,"actual_TL072_input_common_mode_headroom_or_board_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--model",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.model),sort_keys=True,separators=(",",":"),allow_nan=False))
