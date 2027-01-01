"""Separate exact perturbation circuit replay from nonlinear transient refusals."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_generic_pair_dc import IS,BF,BR,VT,reference as dc_reference
from scripts.check_bmc109_generic_pair_pulse import A,PROBES,RATE,FRAMES,reference,stimulus,PROFILES,AMPS,LIMIT
from scripts.spice_decks import diode_probes
PRIOR_SHA="93108db427edb7a7f940d5c2ee846c67a41fa120d98f436db6f3370494993ccd"
def deck(profile):
    rail,ctrl,f=profile;b,e,ca,cb=dc_reference(rail,ctrl,f,0)
    lines=[".netlist","Rinput in base 100k","Rsh base 0 470",f"Ra ca 0 {10000+2000*f}",
        f"Rb cb 0 {12000-2000*f}","Rtail em 0 22k",
        "Ca ca coupleda 10u","Cb cb coupledb 10u","Rminus coupleda minus 10k","Rplusf coupledb plus 10k",
        "Rplus plus 0 100k","Rfb out minus 100k","Gamp 0 internal plus minus 1",f"Ramp internal 0 {A}","Eout out 0 internal 0 1"]
    for name,bn,cn,vb,vc in (("a","base","ca",b,ca),("b","0","cb",0.,cb)):
        gf=IS*math.exp((vb-e)/VT)/VT;gr=IS*math.exp((vb-vc)/VT)/VT
        # Current from the named terminal to the common emitter/collector, using two junction derivatives.
        lines.extend([f"G{name}be {bn} em {bn} em {gf/BF:.17g}",
            f"G{name}bc {bn} {cn} {bn} {cn} {gr/BR:.17g}",
            f"G{name}cf {cn} em {bn} em {gf:.17g}",
            f"G{name}cr {cn} em {bn} {cn} {-gr:.17g}"])
    return "\n".join(lines+[".end",""])
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc109-generic-pair-pulse-1015.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier transient evidence differs")
    prior=json.loads(raw);rows=[]
    for q in prior["rows"]:
        p=q["profile"];amp=q["input_amplitude_v"];x=stimulus(amp)
        want=reference(p,x);want-=want[0]
        _,_,g=diode_probes(deck(p),x,RATE,PROBES,sweep=False);a=np.column_stack([g[n]for n in PROBES])
        err=float(np.max(abs(a-want)))
        rows.append({"profile":p,"input_amplitude_v":amp,"original_nonlinear_error_v":q["max_error_v"],
            "original_nonlinear_pass":q["pass"],"perturbation_error_v":err,"perturbation_pass":err<=LIMIT,
            "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC109_exact_linearized_perturbation_deck_separate_from_nonlinear_transient",
        "prior_sha256":PRIOR_SHA,"rows":rows,"perturbation_passes":sum(q["perturbation_pass"]for q in rows),
        "original_nonlinear_refusals_retained":sum(not q["original_nonlinear_pass"]for q in rows),
        "actual_transistor_dynamics_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
