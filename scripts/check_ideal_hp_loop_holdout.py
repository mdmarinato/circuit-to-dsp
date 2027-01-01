"""Held-out PWL ngspice replay versus compiled generic state-space hosts."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_ideal_hp_loop_runtime import render,source,RATE,LIMIT
from scripts.check_bmc086_linear_loop_transient import transient_deck,PROBES

PRIOR="efe3c5fe25f25c76de801adf95dd375b929c982b93bf082d2d312f5bae39ceac"
GRAPH="91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf"
FRAMES=9600


def stimulus():
    t=np.arange(FRAMES)/RATE
    x=.018*np.sin(2*np.pi*113*t)+.014*np.sin(2*np.pi*1237*t)+.006*np.sin(2*np.pi*7111*t)
    x+=np.interp(np.arange(FRAMES),[0,1024,2200,4096,6000,7200,9599],[0.,.023,-.011,-.011,.025,0.,0.])
    x*=np.minimum(1.,np.arange(FRAMES)/256)
    return x


def measure():
    for name,digest in (("ideal-hp-loop-runtime-782.json",PRIOR),("bmc086-diode-columns-775.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Prior bounded evidence differs")
    original=json.loads((ROOT/"database/source-revision-audits/ideal-hp-loop-runtime-782.json").read_text())
    seen={r["imposed_incremental_resistance_ohm"]for r in original["rows"]}
    graph=json.loads((ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_text())
    available=sorted({r["segment_resistance_ohm"]for r in graph["rows"]if r.get("pass_all")is True}-seen)
    profiles=list(zip(available,(.9,.5,1.,0.,.9),strict=True))
    if len(profiles)!=5:raise ValueError("Held-out resistance population differs")
    x=stimulus();rows=[]
    for r,f in profiles:
        _,_,a=diode_probes(transient_deck(r,f),x,RATE,PROBES,sweep=False)
        spice=np.column_stack([a[p]for p in PROBES]);j,c=render(r,f,x)
        ej=float(max(abs(j-spice).ravel()));ec=float(max(abs(c-spice).ravel()))
        rows.append({"imposed_incremental_resistance_ohm":r,"resonance_fraction":f,
                     "source_sha256":sha256(source(r,f).encode()).hexdigest(),
                     "actual_spice_trace_sha256":sha256(spice.astype("<f8").tobytes()).hexdigest(),
                     "js_max_error_v":ej,"native_max_error_v":ec,"pass":ej<=LIMIT and ec<=LIMIT})
    return {"scope":"generic_fixed_HP_loop_heldout_actual_PWL_ngspice_versus_compiled_hosts",
            "prior_runtime_sha256":PRIOR,"graph_sha256":GRAPH,"rate_hz":RATE,"frames_per_case":FRAMES,
            "scalar_comparisons_per_host":len(rows)*FRAMES*4,"limit_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"prior_refused_bias_conditions_retained":50,
            "real_time_device_and_plugin_ABI_qualified":False,"actual_fitted_diode_and_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
