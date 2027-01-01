"""Forced post-diode reset pulse high-pass and independent FOH reference."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes

PRIOR="12376ac329ae74e45d553ef9dc8e665230038863c339a94a78aeebe36ddcf841"
RATE=192000
FRAMES=4096
HOLD=1536
AMPLITUDES=(1.,5.,10.)
RAMPS=(1,8,32,128)
THRESHOLD=12/101
TAU=.1e-6*10000
LIMIT=2e-5


def stimulus(amplitude,ramp):
    x=np.zeros(FRAMES)
    x[1:ramp+1]=amplitude*np.arange(1,ramp+1)/ramp
    x[ramp+1:HOLD+1]=amplitude
    x[HOLD+1:HOLD+ramp+1]=amplitude*(1-np.arange(1,ramp+1)/ramp)
    return x


def deck(*,mutant=False):
    return "\n".join([".netlist","Cpulse in pulse .1u","Rreturn pulse 0 "+("100k"if mutant else"10k"),".end",""])


def reference(signal):
    dt=1/RATE;rise=-math.expm1(-dt/TAU);decay=1-rise;lp=0.;out=[]
    for i,v in enumerate(signal):
        if i:
            old=signal[i-1];slope=(v-old)/dt
            lp=decay*lp+rise*old+slope*(dt-TAU*rise)
        out.append(v-lp)
    return np.asarray(out)


def edges(signal):
    active=np.flatnonzero(signal>THRESHOLD)
    return [int(active[0]),int(active[-1])]if len(active)else None


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-thresholds-736.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact prior passive threshold differs")
    rows=[]
    for amplitude,ramp in itertools.product(AMPLITUDES,RAMPS):
        signal=stimulus(amplitude,ramp)
        _,_,obs=diode_probes(deck(),signal,RATE,("pulse",),sweep=False)
        actual=obs["pulse"];want=reference(signal)
        error=float(np.max(abs(actual-want)))
        same=edges(actual)==edges(want)
        rows.append({"forced_post_diode_amplitude_v":amplitude,"ramp_frames":ramp,
                     "actual_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":error,"observed_above_reference_threshold_frames":edges(actual),
                     "expected_above_reference_threshold_frames":edges(want),
                     "comparison_edges_equal":same,"pass":error<=LIMIT and same})
    signal=stimulus(5.,8)
    _,_,obs=diode_probes(deck(mutant=True),signal,RATE,("pulse",),sweep=False)
    negative=float(np.max(abs(obs["pulse"]-reference(signal))))
    if negative<=LIMIT:raise ValueError("Wrong reset shunt escaped")
    return {"scope":"BMC075_original_passive_reset_pulse_forced_post_diode_PWL",
            "prior_receipt_sha256":PRIOR,"sample_rate_hz":RATE,"frames":FRAMES,"tau_s":TAU,
            "nominal_threshold_v":THRESHOLD,"limit_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"wrong_shunt_error_v":negative,
            "actual_comparator_pulse_timing_and_diode_qualified":False,
            "actual_CD4066_switch_logic_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
