"""Independent actual ngspice DC holdout versus original generic compiled Vult hosts."""
import json,random,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.ideal_attenuverting_mixer import VULT_SOURCE,validate_frame
from scripts.check_ideal_attenuverting_mixer import render
from scripts.check_bmc049_mixer_dc import deck,run

PRIOR="39a1c622c3391875aee3c400f131d218f265050239ba7ce40782211b304d590e"
LIMIT=5e-6

def frames():
    rng=random.Random(696)
    rows=[]
    for i in range(160):
        x=[rng.uniform(-.1,.1) for _ in range(5)]
        f=[rng.randrange(0,33)/32 for _ in range(5)]
        if i%8==0:f=[.5]*5
        if i%8==1:x=[0.]*5
        rows.append(validate_frame(x+f))
    return rows

def measure():
    raw=(ROOT/"database/source-revision-audits/ideal-attenuverting-mixer-695.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior host receipt differs")
    x=frames();j,c=render(x);spice=[]
    for row in x:
        measured=run(deck(row[5:],1000.,100000.,row[:5]))
        spice.append(measured[:5]+measured[-1:])
    a=np.asarray(spice)
    if a.shape!=j.shape or not np.isfinite(a).all():raise ValueError("Incomplete independent reference")
    ej=np.max(abs(j-a),axis=0);ec=np.max(abs(c-a),axis=0)
    return {"scope":"generic_ideal_five_cell_independent_ngspice_DC_holdout_actual_Vult_hosts",
            "prior_host_receipt_sha256":PRIOR,"source_sha256":sha256(VULT_SOURCE.encode()).hexdigest(),
            "fixture_sha256":sha256(json.dumps(x,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
            "frames":len(x),"scalar_comparisons_per_host":int(a.size),"limit_V":LIMIT,
            "JS_max_error_per_observation_V":ej.tolist(),"native_max_error_per_observation_V":ec.tolist(),
            "pass":bool(np.max(ej)<=LIMIT and np.max(ec)<=LIMIT),
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
