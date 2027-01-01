"""Open hold sensitivity under imposed signed leakage; no candidate 5 V leakage claim."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc050_sample_tap_dc import A
RATE=4096
FRAMES=4096
CAP=.22e-6
LIMIT=2e-5
INITIALS=(1.,4.)
CURRENTS=(-100e-9,-1e-9,0.,1e-9,100e-9)
SLEW=(0.,1e6)
LOAD=22000.
PROBES=("switchside","store","sampleout")
def deck(initial,current,slew):
    return "\n".join([".netlist",f"Ileak 0 switchside DC {current:.17g}",segment("slew","switchside","store",slew),
        "Cstore store 0 .22u",f".ic V(store)={initial:.17g}",f"Ebuf buf 0 store buf {A}",
        "Rout buf sampleout 1k",f"Rload sampleout 0 {LOAD}"," .end".strip(),""])
def reference(initial,current,slew):
    t=np.arange(FRAMES)/RATE
    store=initial+current*t/CAP
    return np.column_stack([store+current*slew,store,store*A/(A+1)*LOAD/(LOAD+1000)])
def measure():
    rows=[];x=np.zeros(FRAMES)
    for initial,current,slew in itertools.product(INITIALS,CURRENTS,SLEW):
        want=reference(initial,current,slew)
        _,_,obs=diode_probes(deck(initial,current,slew),x,RATE,PROBES,sweep=False)
        actual=np.column_stack([obs[p]for p in PROBES]);err=float(np.max(abs(actual-want)))
        rows.append({"initial_storage_v":initial,"imposed_signed_current_a":current,"slew_ohm":slew,"max_error_v":err,
                     "storage_drift_v":float(actual[-1,1]-actual[0,1]),"actual_trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "pass":err<=LIMIT})
    return {"scope":"BMC050_open_switch_hold_with_hypothetical_imposed_constant_leakage_current",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
            "cap_f":CAP,"output_load_ohm":LOAD,"diagnostic_currents_are_not_actual_CD4066_5V_leakage_spec":True,
            "actual_switch_and_capacitor_leakage_and_charge_injection_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
