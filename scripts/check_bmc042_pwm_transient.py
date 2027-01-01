"""Forced synthetic 0–5 V PWM patterns and original RC reconstruction."""
import argparse
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
from scripts.spice_decks import diode_probes
from scripts.check_super_vcas_slider_cv import segment
RATE=192000
FRAMES=8192
FREQ=(250,1000,8000)
DUTY=(.25,.5,.75)
SOURCES=(0.,1000.)
LOAD=10000.
A=1e6
LIMIT=2e-5
PROBES=("held","buffer","out")
def stimulus(freq,duty):
    period=RATE//freq
    v=5.*((np.arange(FRAMES)%period)<int(period*duty)).astype(float)
    v[0]=0.;return v
def deck(rs,mutant=False):
    return "\n".join([".netlist",segment("source","in","PWM",rs),"Rfilter PWM held "+("3.3k"if mutant else"33k"),
                       "Cfilter held 0 .1u",f"Ebuffer buffer 0 held buffer {A}","Rseries buffer out 1k",
                       f"Rload out 0 {LOAD}",".end",""])
def reference(rs,u):
    tau=(33000+rs)*1e-7;step=1/RATE;decay=math.exp(-step/tau);one=-math.expm1(-step/tau)
    ramp=1-tau/step*one;state=0.;held=[state]
    for a,b in zip(u[:-1],u[1:]):
        state=decay*state+one*a+ramp*(b-a);held.append(state)
    h=np.asarray(held);buf=h*A/(A+1)
    return np.column_stack([h,buf,buf*LOAD/(1000+LOAD)])
def measure(directory):
    d=pinned(directory);rows=[]
    for freq,duty,rs in itertools.product(FREQ,DUTY,SOURCES):
        u=stimulus(freq,duty);_,_,a=diode_probes(deck(rs),u,RATE,PROBES,sweep=False)
        got=np.column_stack([a[p]for p in PROBES]);want=reference(rs,u);err=float(np.max(abs(got-want)))
        tail=got[-2*(RATE//freq):,2]
        rows.append({"hypothetical_pwm_hz":freq,"hypothetical_duty":duty,"source_resistance_ohm":rs,
                     "trace_sha256":sha256(got.astype("<f8").tobytes()).hexdigest(),"max_error_v":err,
                     "tail_observed_p2p_v":float(np.ptp(tail)),"tail_observed_mean_v":float(np.mean(tail)),"pass":err<=LIMIT})
    u=stimulus(1000,.5);_,_,a=diode_probes(deck(0.,True),u,RATE,PROBES,sweep=False)
    mutation=float(np.max(abs(np.column_stack([a[p]for p in PROBES])-reference(0.,u))))
    if mutation<=LIMIT:raise ValueError("Wrong PWM filter resistance escaped")
    return {"scope":"BMC042_forced_PWM_PWL_rc_reconstruction_not_firmware",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "frames_per_case":FRAMES,"rate_hz":RATE,"limit_v":LIMIT,"wrong_filter_resistor_error_v":mutation,
            "actual_firmware_PWM_schedule_and_bit_depth_qualified":False,"actual_driver_or_amplifier_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
