"""Qualitative source-photo holdout with synthetic ramp and compiled conditional mixer."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc059_intake import pinned
from scripts.check_bmc059_mix_vult import render,SCENARIOS,GROUPS,JL,CL
HALF=1024
EDGE=1e-4
TIE=1e-7
def stimulus():
    up=-4+(np.arange(HALF)+.5)*8/HALF
    return np.r_[up,up[::-1]]
def metrics(y):
    halves=(y[:HALF],y[HALF:])
    out=[]
    for h in halves:
        changes=np.abs(np.diff(h,axis=0))>EDGE
        positions=[np.flatnonzero(changes[:,k])+1 for k in range(3)]
        affected=[np.flatnonzero(c).tolist()for c in changes if np.any(c)]
        steps=[len(np.unique(np.round(h[:,k],5)))for k in range(3)]
        spacing=np.diff(positions[1]).tolist()
        out.append({"step_counts":steps,"crossing_positions":[v.tolist()for v in positions],
                    "affected_output_indices":affected,"5MX_interior_intervals_samples":spacing,
                    "interior_spacing_uniform":bool(len(spacing)==3 and max(spacing)-min(spacing)<=1)})
    return out
def measure(directory):
    doc=pinned(directory)["documentation.pdf"];prior=(ROOT/"database/source-revision-audits/bmc059-mix-states-952.json").read_bytes()
    m=json.loads(prior);x=stimulus();rows=[]
    expected_groups=[[0,1,2],[2],[1,2],[2],[1,2],[2],[0,1,2]]
    for i,scenario in enumerate(SCENARIOS):
        thresholds=np.linspace(-3,3,7) if i==0 else np.linspace(3,-3,7)
        margins=x[:,None]-thresholds
        if np.any(abs(margins)<=TIE):raise ValueError("Synthetic ramp accidentally hits numerical tie")
        words=np.where(margins>0,1,-1)
        lookup={tuple(q["bits_top_to_bottom"]):q["actual_v"][-3:]for q in m["rows"]if q["nominal_supply_v"]==scenario[0]}
        target=np.asarray([lookup[tuple((w+1)//2)]for w in words])
        s,j,c=render(scenario,words)
        jm,cm=metrics(j),metrics(c)
        good=all(q["step_counts"]==[3,5,8] and q["affected_output_indices"]==expected_groups and q["interior_spacing_uniform"] for q in jm+cm)
        ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        rows.append({"scenario":scenario,"thresholds_v":thresholds.tolist(),"js_metrics":jm,"native_metrics":cm,
                     "js_spice_word_error_v":ej,"native_spice_word_error_v":ec,"source_sha256":sha256(s.encode()).hexdigest(),
                     "pass":good and ej<=JL and ec<=CL})
    # A plausible adjacent-center mutation keeps five levels but violates the photographed interior spacing.
    old=GROUPS["5MX"]
    try:
        GROUPS["5MX"]=(0,1,4,6)
        words=np.where(x[:,None]-np.linspace(-3,3,7)>0,1,-1)
        _,j,c=render(SCENARIOS[0],words)
        mutant=metrics(j)+metrics(c)
    finally:
        GROUPS["5MX"]=old
    return {"scope":"BMC059_qualitative_author_scope_photo_step_shape_with_independent_synthetic_ramp_no_audio",
            "source_sha256":sha256(doc).hexdigest(),"source_page":2,"qualitative_photo_levels":[3,5,8],
            "source_photo_calibrated_voltage_timing_qualified":False,"prior_mix_sha256":sha256(prior).hexdigest(),
            "rows":rows,"passes":sum(q["pass"]for q in rows),"frames_per_profile":len(x),"scalar_comparisons_per_host":len(rows)*len(x)*3,
            "adjacent_center_mutant_metrics":mutant,"mutant_retains_five_levels":all(q["step_counts"][1]==5 for q in mutant),
            "mutant_uniform_spacing_refused":all(not q["interior_spacing_uniform"]for q in mutant),
            "actual_comparator_transfer_and_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
