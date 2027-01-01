"""Original timing bleed under imposed initial capacitor and source control thresholds."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=200
FRAMES=1601
TAU=1.
LIMIT=1e-5
PRESETS=(3.,8.,12.)
def status(th,v0):
    if th<=0:return "nonpositive_no_finite_falling_crossing",None
    if th>=v0:return "initial_level_not_above_threshold",None
    return "finite_ideal_decay_crossing",TAU*math.log(v0/th)
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc070-length-cv-1121.json").read_bytes()
    controls=json.loads(raw)["rows"];t=np.arange(FRAMES)/RATE
    rows=[];traces=[]
    for v0 in PRESETS:
        d="\n".join([".netlist","Rbleed timing 0 100k","Ctiming timing 0 10u",f".ic V(timing)={v0}",".end",""])
        _,_,g=diode_probes(d,np.zeros(FRAMES),RATE,("timing",),sweep=False)
        actual=g["timing"];want=v0*np.exp(-t/TAU);e=float(np.max(abs(actual-want)))
        traces.append({"imposed_initial_cap_v":v0,"max_error_v":e,"numeric_pass":e<=LIMIT,
                       "trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest()})
        for idx,control in enumerate(controls):
            th=control["ideal_v"][-1];kind,cross=status(th,v0)
            above=actual>th
            observed=None;err=None
            if cross is not None and cross<=t[-1]:
                idxs=np.flatnonzero(~above)
                if len(idxs):observed=float(t[idxs[0]]);err=observed-cross
            numeric=(kind!="finite_ideal_decay_crossing" and (bool(np.all(above))if th<=0 else not bool(above[0])))or (
                cross is not None and ((cross>t[-1] and bool(np.all(above)))or(err is not None and -1/RATE<=err<=1/RATE)))
            rows.append({"control_row":idx,"initial_cap_v":v0,"ideal_length_threshold_v":th,"duration_class":kind,
                         "ideal_crossing_s":cross,"observed_first_below_sample_s":observed,"sample_quantization_error_s":err,
                         "conditional_outside_author_range":cross is not None and not .005<=cross<=5.,"numeric_pass":bool(numeric)})
    return {"scope":"BMC070_original_bleed_rc_imposed_initial_charge_and_fixed_source_control_thresholds",
            "control_receipt_sha256":sha256(raw).hexdigest(),"traces":traces,"rows":rows,"passes":sum(q["numeric_pass"]for q in rows),
            "finite_cases":sum(q["duration_class"]=="finite_ideal_decay_crossing"for q in rows),
            "nonpositive_cases":sum(q["duration_class"]=="nonpositive_no_finite_falling_crossing"for q in rows),
            "initial_not_above_cases":sum(q["duration_class"]=="initial_level_not_above_threshold"for q in rows),
            "outside_author_range_finite_cases":sum(q["conditional_outside_author_range"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,
            "actual_initial_charge_comparator_offset_pot_taper_and_gate_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
