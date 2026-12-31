"""Actual two-leg ideal passive transient versus independent FOH half-circuit."""
import argparse,json,math,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_intake import pinned
from scripts.check_bmc047_differential_boundary import deck,DIFF_LOADS,PROBES
from scripts.spice_decks import diode_probes

PRIOR_SHA="56b5b9da0dba27dc028cfc28befa59fa609aa6e59784b2553ebfa44ad9bd0736"
RATE=48000
FRAMES=19200
HOLD=4800
LIMIT=2e-5

def stimulus():
    v=np.zeros(FRAMES);v[1:HOLD+1]=.1
    return v

def transient_deck(load,*,single=False):
    raw=deck((1.,-1.),load,(None,None),single=single)
    rows=[l for l in raw.splitlines()[1:-1]if not l.startswith("Vdrive")]
    return "\n".join([".netlist","Epositive srcp 0 in 0 1","Enegative srcn 0 in 0 -1",*rows,".end",""])

def reference(load,signal):
    half=load/2
    equiv=1/(1/10000+1/(1000+half))
    tau=equiv*5e-6
    dt=1/RATE
    one_minus=-math.expm1(-dt/tau);a=1-one_minus
    lp=0.;cap=[];out=[]
    for j,v in enumerate(signal):
        if j:
            before=signal[j-1];m=(v-before)/dt
            lp=a*lp+one_minus*before+m*(dt-tau*one_minus)
        hp=v-lp
        cap.append(hp);out.append(hp*half/(1000+half))
    c=np.asarray(cap);o=np.asarray(out)
    return tau,np.column_stack([c,-c,o,-o])

def measure(directory):
    pinned(directory)
    prior=(ROOT/"database/source-revision-audits/bmc047-differential-boundary-673.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier passive boundary identity changed")
    signal=stimulus();rows=[]
    for load in DIFF_LOADS:
        _,_,observed=diode_probes(transient_deck(load),signal,RATE,PROBES,sweep=False)
        actual=np.column_stack([observed[p]for p in PROBES]);tau,want=reference(load,signal)
        err=float(np.max(abs(actual-want)))
        diff=actual[:,2]-actual[:,3];common=(actual[:,2]+actual[:,3])/2
        rows.append({"hypothetical_differential_load_ohm":load,"ideal_half_circuit_tau_s":tau,
                     "observations_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_V":err,"peak_differential_V":float(max(abs(diff))),
                     "last_differential_V":float(diff[-1]),"max_common_mode_V":float(max(abs(common))),
                     "pass":err<=LIMIT})
    _,_,wrong=diode_probes(transient_deck(2000.,single=True),signal,RATE,PROBES,sweep=False)
    _,want=reference(2000.,signal);bad=float(np.max(abs(np.column_stack([wrong[p]for p in PROBES])-want)))
    if bad<=LIMIT:raise ValueError("Single capacitor transient substitution escaped")
    return {"scope":"BMC047_matched_ideal_series_pair_differential_PWL_transient",
            "prior_passive_receipt_sha256":PRIOR_SHA,"sample_rate_Hz":RATE,"frames_per_case":FRAMES,
            "hold_frames":HOLD,"limit_V":LIMIT,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "rows":rows,"single_cap_mutation_max_error_V":bad,
            "actual_electrolytic_charge_and_driver_slew_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
