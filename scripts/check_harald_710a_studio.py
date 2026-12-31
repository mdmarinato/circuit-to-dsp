"""Run the exact web-served callback against all independent SPICE driver pairs."""
import itertools
import json
import subprocess
from pathlib import Path
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_harald_710a import deck, FREQS, PROBES, INPUTS
from scripts.spice_decks import ac_responses


def check(pairs):
    refs=ac_responses({f"{a}-{b}-{side}":deck((a,b),side)
                       for a,b in pairs for side in (0,1)},FREQS,probes=PROBES)
    raw=subprocess.check_output(["node","-e",'''
const {pairs,inputs}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const m=require('./web/harald-710a-model.js');
console.log(JSON.stringify(pairs.map(p=>inputs.map(x=>m.evaluate(p,x)))));
'''],input=json.dumps({"pairs":pairs,"inputs":INPUTS.tolist()}).encode(),cwd=ROOT,timeout=20)
    values=np.asarray(json.loads(raw))
    if values.shape!=(len(pairs),len(INPUTS),10) or not np.isfinite(values).all():
        raise ValueError("Incomplete compiled web callback.")
    worst=0.0
    for index,(a,b) in enumerate(pairs):
        expected=INPUTS[:,[a-1,b-1]]@np.asarray([refs[f"{a}-{b}-{side}"][1] for side in (0,1)]).real
        worst=max(worst,float(np.max(np.abs(values[index]-expected))))
    if worst>1e-7:
        raise ValueError("Web callback exceeds the independent 1e-7 V bound.")
    return {"scope":"actual_generated_web_callback_only","driver_pairs":len(pairs),
            "output_values":int(values.size),"max_error_v":worst,"tolerance_v":1e-7,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(check(list(itertools.product(range(1,6),range(6,11)))),indent=2))
