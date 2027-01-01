"""Four translated comparator candidates under both pinned RC populations."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.check_bmc071_cd4001_candidate import TABLE
from scripts.check_bmc071_input_cap_variants import signals,deck as rc_deck,RATE,FRAMES
from scripts.spice_decks import diode_probes
def deck(model,x,rail,c):
    lines=rc_deck(x,1000.,c).splitlines()[:-1]
    lines=[f"Vp vp 0 DC {rail}"if a.startswith("Vp vp")else a for a in lines]
    lines.append(f"Vn vn 0 DC {-rail}")
    for j in range(4):
        lines.extend([f"Xcmp{j} edge{j} th vp vn raw{j} TL074",
                      f"Bpull{j} raw{j} 0 I=max((v(raw{j})-.7)/100000,0)",
                      f"Blogic{j} logic{j} 0 V=max(v(raw{j})-.7,0)"])
    return "\n".join(lines+model.strip().splitlines()+[".end",""])
def measure(tl074):
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for rail,c,offset in itertools.product((10.,12.,15.),(1e-8,1e-7),(48,240)):
        x=signals(offset);probes=tuple([f"edge{j}"for j in range(4)]+["th"]+[f"raw{j}"for j in range(4)]+[f"logic{j}"for j in range(4)])
        _,_,g=diode_probes(deck(model,x,rail,c),x[:,0],RATE,probes,sweep=False)
        edge=np.column_stack([g[f"edge{j}"]for j in range(4)])
        raw=np.column_stack([g[f"raw{j}"]for j in range(4)])
        logic=np.column_stack([g[f"logic{j}"]for j in range(4)])
        ideal=edge>g["th"][:,None]
        cond=next((q for q in TABLE if q["vdd_v"]==rail),None)
        if cond is None:
            classified=ambiguous=mismatch=None
        else:
            ambiguous=(logic>cond["VIL_max_v"])&(logic<cond["VIH_min_v"])
            high=logic>=cond["VIH_min_v"]
            classified=int(np.count_nonzero(~ambiguous));mismatch=int(np.count_nonzero((high!=ideal)&~ambiguous))
            ambiguous=int(np.count_nonzero(ambiguous))
        rows.append({"forced_supply_rail_v":rail,"source_cap_f":c,"input_offset_samples":offset,
                     "raw_sign_mismatches":int(np.count_nonzero((raw>0)!=ideal)),
                     "candidate_table_classified_samples":classified,"candidate_table_ambiguous_samples":ambiguous,
                     "candidate_table_classified_mismatches":mismatch,
                     "trace_sha256":sha256(np.column_stack(tuple(g.values())).astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC071_original_four_input_RC_and_translated_TL074_candidate_levels_two_ceramic_populations",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"frames_per_case":FRAMES,"rate_hz":RATE,
            "raw_sign_mismatches":sum(q["raw_sign_mismatches"]for q in rows),
            "table_ambiguous_samples":sum(q["candidate_table_ambiguous_samples"]or 0 for q in rows),
            "table_classified_mismatches":sum(q["candidate_table_classified_mismatches"]or 0 for q in rows),
            "untabulated_12v_observations":sum(FRAMES*4 for q in rows if q["candidate_table_classified_samples"]is None),
            "native_POLY_engine_qualified":False,"actual_comparator_overload_recovery_NOR_dynamics_and_cap_population_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
