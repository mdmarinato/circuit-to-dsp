"""Conditional one-channel synchronous clock duty, averaged conductance boundary."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_bmc034_fixed_filter_ac import deck as fixed_deck,resonance
CAP=22e-9
RON=100.
PERIOD=100e-6
POINTS=64
RATE=POINTS/PERIOD
CYCLES=32
LIMIT=2e-5
DUTIES=(.25,.5,.75)
FRACTIONS=(.1,.8)
LOADS=(10000.,22000.,47000.)
PROBES=("bp","lp","hp")
def geff(duty):return 1/470000+duty/(1000+RON)
def deck(duty,f):
    lines=[l for l in fixed_deck(CAP,"open",f,LOADS).splitlines()if l and l!=".end"]
    lines += [f"Vclock clk 0 PULSE(0 1 0 1n 1n {duty*PERIOD-1e-9:.17g} {PERIOD:.17g})",
              "Sbp hp sb clk 0 idealSW","Rswb sb bpminus 1k",
              "Slp bp sl clk 0 idealSW","Rswl sl lpminus 1k",
              ".model idealSW SW(Ron=100 Roff=1e12 Vt=.5 Vh=0)"]
    return "\n".join(lines+[".end",""])
def stimulus(midstep=False):
    x=np.full(POINTS*CYCLES+1,.2);x[0]=0.
    if midstep:x[2*POINTS+POINTS//2:]=-.2
    return x
def transition(f,duty):
    rg,rb=resonance(f);s=1/10000+1/rb+1/rg;alpha=(1/10000)/s;beta=(1/rb)/s
    augmented=np.array([[-2*beta,1.,-2*alpha],[-1.,0.,0.],[0.,0.,0.]])
    return expm(augmented*geff(duty)*PERIOD/CAP)
def replay(actual,x,f,duty):
    # The first complete period contains the initial PWL ramp and is excluded.
    t=transition(f,duty);z=actual[POINTS,:2].copy();out=[z.copy()]
    for k in range(1,CYCLES):
        z=(t@np.r_[z,x[k*POINTS]])[:2]
        out.append(z.copy())
    return np.asarray(out)
def measure():
    rows=[]
    for duty,f in itertools.product(DUTIES,FRACTIONS):
        x=stimulus()
        _,_,obs=diode_probes(deck(duty,f),x,RATE,PROBES,sweep=False)
        actual=np.column_stack([obs[p]for p in PROBES])
        want=replay(actual,x,f,duty);boundaries=actual[POINTS::POINTS,:2]
        err=float(np.max(abs(boundaries-want)))
        rows.append({"imposed_period_s":PERIOD,"duty":duty,"imposed_on_resistance_ohm":RON,"resonance_fraction":f,
                     "integrated_conductance_equivalent_ohm":1/geff(duty),"boundary_count":len(boundaries),
                     "max_error_v":err,"boundary_sha256":sha256(boundaries.astype("<f8").tobytes()).hexdigest(),"pass":err<=LIMIT})
    x=stimulus(True);_,_,obs=diode_probes(deck(.25,.1),x,RATE,PROBES,sweep=False)
    actual=np.column_stack([obs[p]for p in PROBES]);boundaries=actual[POINTS::POINTS,:2]
    naive=replay(actual,x,.1,.25)
    mid=float(np.max(abs(boundaries-naive)))
    return {"scope":"BMC034_imposed_synchronous_held_input_ideal_state_boundary_conductance_average",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"points_per_period":POINTS,
            "cycles":CYCLES,"midcycle_input_step_held_assumption_error_v":mid,"midcycle_assumption_refused":mid>LIMIT,
            "actual_clock_frequency_and_DG202_transition_leakage_qualified":False,
            "actual_second_filter_connectivity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
