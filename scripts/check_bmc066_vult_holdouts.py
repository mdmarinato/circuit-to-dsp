"""BMC066 fixed six-output compiled holdouts with ngspice basis replay."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_bmc066_six_outputs import MASKS,deck,run
from scripts.check_bmc066_six_vult import render,JS_LIMIT,NATIVE_LIMIT
FRAMES=4096
RATE=48000
HOLDOUTS=(((3300.,4700.),(4700.,22000.,1800.,39000.,6800.,150000.)),
          ((8200.,510.),(33000.,5600.,91000.,820.,27000.,12000.)))

def measure(directory):
    d=pinned(directory)
    t=np.arange(FRAMES)/RATE
    x=np.column_stack((.53*np.sin(2*np.pi*173*t)+.11*np.cos(2*np.pi*3001*t),
                       .47*np.cos(2*np.pi*431*t)-.15*np.sin(2*np.pi*1987*t)))
    rows=[]
    for mask in MASKS:
        for rs,load in HOLDOUTS:
            s,j,c=render((mask,rs,load),x)
            # Independent SPICE basis solves; imposed finite ideal topology is linear.
            basis=np.asarray([run(deck(mask,drive,rs,load))[-6:] for drive in ((1.,0.),(0.,1.))])
            target=x@basis
            ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
            rows.append({"mask":mask,"source_ohm":rs,"loads_ohm":load,"spice_basis":basis.tolist(),
                         "source_sha256":sha256(s.encode()).hexdigest(),
                         "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                         "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                         "spice_basis_replay_sha256":sha256(target.astype("<f8").tobytes()).hexdigest(),
                         "js_spice_error_v":ej,"native_spice_error_v":ec,
                         "js_pass":ej<=JS_LIMIT,"native_pass":ec<=NATIVE_LIMIT})
    return {"scope":"BMC066_held_out_fixed_finite_ideal_Vult_JS_native_against_independent_SPICE_DC_basis",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,
            "frames_per_profile":FRAMES,"rate_hz":RATE,"scalar_comparisons_per_host":len(rows)*FRAMES*6,
            "js_limit_v":JS_LIMIT,"native_limit_v":NATIVE_LIMIT,
            "js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "dynamic_TL072_supply_plugin_or_hardware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
