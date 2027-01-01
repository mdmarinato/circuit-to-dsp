"""Actual ideal passive delay path, independent FOH and conditional comparator decisions."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_bmc079_threshold_offsets import reference as thresholds

PRIOR="513b8a2ff5ca07f2fc782ceff6e582a025a9f1adccddf06f1f0e5b2d90455ee5"
RATE=192000
FRAMES=8192
FRACTIONS=(0.,.1,.5,1.)
THRESHOLD_FRACTIONS=((0.,0.),(.1,.1),(.5,.5))
LIMIT=2e-5
EQUALITY_MARGIN=1e-4


def stimulus():
    indices=np.array([0,512,1024,1536,2560,3072,4096,5120,6144,7168,8191])
    levels=np.array([0.,2.,2.,-3.,-3.,0.,0.,4.,-1.,-1.,0.])
    return np.interp(np.arange(FRAMES),indices,levels)


def deck(f,*,mutant=False):
    r=100+(100000 if mutant else 1000000)*f
    return "\n".join([".netlist",f"Rtime in delay {r:.17g}","Ctime delay 0 .1u",".end",""])


def reference(f,signal):
    tau=(100+1000000*f)*.1e-6
    dt=1/RATE;rise=-math.expm1(-dt/tau);decay=1-rise;y=0.;out=[]
    for i,v in enumerate(signal):
        if i:
            before=signal[i-1];slope=(v-before)/dt
            y=decay*y+rise*before+slope*(dt-tau*rise)
        out.append(y)
    return tau,np.asarray(out)


def states(signal,delay,fractions):
    # Compare only mathematical ideal signs, with explicit boundary margin.
    pairs=np.array([thresholds(12.,1000000.,v,fractions)for v in signal])
    rise=pairs[:,0]-delay
    fall=delay-pairs[:,1]
    out=np.where(rise>0,1,np.where(fall>0,-1,0))
    ambiguous=(abs(rise)<=EQUALITY_MARGIN)|(abs(fall)<=EQUALITY_MARGIN)
    return out,ambiguous


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc079-threshold-offsets-749.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact threshold receipt differs")
    signal=stimulus();rows=[]
    for f in FRACTIONS:
        _,_,o=diode_probes(deck(f),signal,RATE,("delay",),sweep=False)
        actual=o["delay"];tau,want=reference(f,signal)
        err=float(np.max(abs(actual-want)))
        compares=[]
        for g in THRESHOLD_FRACTIONS:
            s,ambiguous=states(signal,want,g);a,actual_ambiguous=states(signal,actual,g)
            skip=ambiguous|actual_ambiguous
            mismatches=int(np.count_nonzero((s!=a)&~skip))
            compares.append({"threshold_electrical_fractions":g,
                            "checked_frames":int(np.count_nonzero(~skip)),
                            "equality_margin_refused_frames":int(np.count_nonzero(skip)),
                            "mismatches":mismatches,
                            "rise_frames":int(np.count_nonzero((s==1)&~skip)),
                            "stay_frames":int(np.count_nonzero((s==0)&~skip)),
                            "fall_frames":int(np.count_nonzero((s==-1)&~skip))})
        rows.append({"electrical_time_fraction":f,"tau_s":tau,
                     "actual_delay_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":err,"conditional_decisions":compares,
                     "pass":err<=LIMIT and all(c["mismatches"]==0 for c in compares)})
    _,_,o=diode_probes(deck(.5,mutant=True),signal,RATE,("delay",),sweep=False)
    error=float(np.max(abs(o["delay"]-reference(.5,signal)[1])))
    if error<=LIMIT:raise ValueError("Wrong time pot mutation escaped")
    return {"scope":"BMC079_visible_passive_time_path_and_conditional_sign_decisions",
            "prior_receipt_sha256":PRIOR,"rate_hz":RATE,"frames_per_case":FRAMES,
            "voltage_limit_v":LIMIT,"equality_margin_v":EQUALITY_MARGIN,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"wrong_time_pot_error_v":error,
            "actual_comparator_logic_timing_qualified":False,"actual_taper_and_gate_voltage_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
