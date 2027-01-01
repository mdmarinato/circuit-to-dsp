"""Held-out eight-lane generic compiled output against independent ngspice PWL."""
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_ideal_trimmed_balanced_runtime import source,render,TRIMS,FRACTIONS,LOAD,SHUNTS,RS,RATE
from scripts.check_bmc094_coupling_transient import transient_deck,PROBES
from scripts.spice_decks import diode_probes

PRIOR="7d596140f98f9b6d84c598335f716b34d014e873dc4c49c49a4dea930a4c9cc7"
FRAMES=4800
LIMIT=2e-5


def fixtures():
    rng=np.random.default_rng(720)
    t=np.arange(FRAMES)/RATE
    x=np.column_stack([.021*np.sin(2*np.pi*(317+53*k)*t)+.016*np.sin(2*np.pi*(1631+137*k)*t)
                       +.013*np.where(np.arange(FRAMES)<1800,1,-1)
                       +.007*rng.choice((-1.,1.),size=FRAMES)
                       for k in range(8)])
    x[0]=0.
    return x


def measure():
    raw=(ROOT/"database/source-revision-audits/ideal-trimmed-balanced-runtime-719.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior compiled source receipt differs")
    x=fixtures();rows=[]
    for trim in TRIMS:
        code=source(trim);j,c=render(code,x)
        for k,f in enumerate(FRACTIONS):
            sig=x[:,k]*trim*f/(68000+RS+trim*f)
            _,_,obs=diode_probes(transient_deck(LOAD,SHUNTS),sig,RATE,PROBES,sweep=False)
            target=np.column_stack([obs[p]for p in PROBES])
            js=j[:,2*k:2*k+2];native=c[:,2*k:2*k+2]
            ej=float(np.max(abs(js-target)));ec=float(np.max(abs(native-target)))
            rows.append({"trim_total_ohm":trim,"lane":k,"fraction":f,
                         "source_sha256":sha256(code.encode()).hexdigest(),
                         "independent_trace_sha256":sha256(target.astype("<f8").tobytes()).hexdigest(),
                         "JS_max_error_v":ej,"native_max_error_v":ec,
                         "pass":ej<=LIMIT and ec<=LIMIT})
    return {"scope":"original_generic_eight_lane_matched_FOH_independent_ngspice_holdout",
            "prior_receipt_sha256":PRIOR,"rate_hz":RATE,"frames_per_lane":FRAMES,
            "limit_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "scalar_comparisons_per_host":len(rows)*FRAMES*2,
            "actual_eight_channel_package_and_supply_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
