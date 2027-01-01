"""BMC101 envelope passive release and loaded ideal buffer, forced diode open."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import diode_probes
FRACTIONS=(0.,.001,.01,.1,1.)
INITIAL=(.1,1.,5.)
LOADS=(10000.,100000.)
FRAMES=4096
A=1e6
LIMIT=2e-5
PROBES=("held","buffer","out")
def tau(frac):return (1000+frac*1000000)*4.7e-6
def deck(frac,initial,load,mutant=False):
    r=1000 if not mutant else 100
    return "\n".join([".netlist","Cenv held 0 4.7u",segment("pot","held","lower",frac*1000000),
                       f"Rmin lower 0 {r}",f".ic V(held)={initial}",f"Ebuffer buffer 0 held buffer {A}",
                       "Rseries buffer out 1k",f"Rload out 0 {load}",".end",""])
def reference(frac,initial,load,rate):
    t=np.arange(FRAMES)/rate;held=initial*np.exp(-t/tau(frac));buf=held*A/(A+1)
    return np.column_stack([held,buf,buf*load/(1000+load)])
def measure(directory):
    d=pinned(directory);rows=[];stim=np.zeros(FRAMES)
    for frac,initial,load in itertools.product(FRACTIONS,INITIAL,LOADS):
        rate=512/tau(frac)
        _,_,a=diode_probes(deck(frac,initial,load),stim,rate,PROBES,sweep=False)
        got=np.column_stack([a[p]for p in PROBES]);want=reference(frac,initial,load,rate);err=float(np.max(abs(got-want)))
        rows.append({"electrical_fraction":frac,"initial_envelope_v":initial,"imposed_output_load_ohm":load,
                     "tau_s":tau(frac),"diagnostic_sample_rate_hz":rate,"actual_trace_sha256":sha256(got.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":err,"pass":err<=LIMIT})
    rate=512/tau(0.);_,_,a=diode_probes(deck(0.,1.,10000.,True),stim,rate,PROBES,sweep=False)
    error=float(np.max(abs(np.column_stack([a[p]for p in PROBES])-reference(0.,1.,10000.,rate))))
    if error<=LIMIT:raise ValueError("Wrong minimum release resistance escaped")
    return {"scope":"BMC101_visible_envelope_RC_release_initialized_and_diode_forced_open",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "frames_per_case":FRAMES,"limit_v":LIMIT,"wrong_minimum_resistor_error_v":error,
            "minimum_tau_s":tau(0.),"maximum_tau_s":tau(1.),"input_diode_forced_open":True,
            "actual_diode_leakage_capacitor_and_buffer_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
