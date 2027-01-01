"""All forced switch phase combinations for the two visible hold capacitors."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_super_vcas_slider_cv import segment

PRIOR="1dff02618eefb0817d62b2ffc3a82162e304c1831649cb7abec11d3266cb47e0"
RATE=1000000
FRAMES=4096
CAP=.1e-6
RON=(125.,400.)
SMOOTH=(0.,500000.)
MASKS=tuple(itertools.product((False,True),repeat=3))
LIMIT=2e-5
REF=1e12
INITIAL=(10.,1.)


def reference(mask,ron,smooth):
    transfer,reset,discharge=mask
    gt=1/(ron+smooth)if transfer else 0.
    gr=1/ron if reset else 0.
    gd=1/(10000+2*ron)if discharge else 0.
    g=np.array([[gt+gr+1/REF,-gt],[-gt,gt+gd+1/REF]])
    eigen,u=np.linalg.eigh(g/CAP)
    t=np.arange(FRAMES)/RATE
    x=(np.exp(-np.outer(t,eigen))*(u.T@np.asarray(INITIAL)))@u.T
    return x


def deck(mask,ron,smooth,*,mutant=False):
    transfer,reset,discharge=mask
    lines=[".netlist","C1 held 0 .1u","C2 output 0 .1u",".ic V(held)=10 V(output)=1",
           "Rdiag1 held 0 1e12","Rdiag2 output 0 1e12"]
    if transfer:
        lines +=[f"Rtransfer held middle {ron:.17g}",segment("smooth","middle","output",smooth)]
    if reset:lines +=[f"Rreset held 0 {ron:.17g}"]
    if discharge or mutant:
        lines+=["Rlim output mid1 10k",f"Rone mid1 mid2 {ron:.17g}",f"Rtwo mid2 0 {ron:.17g}"]
    return "\n".join(lines+[".end",""])


def observe(mask,ron,smooth,*,mutant=False):
    _,_,o=diode_probes(deck(mask,ron,smooth,mutant=mutant),np.zeros(FRAMES),RATE,("held","output"),sweep=False)
    return np.column_stack([o["held"],o["output"]])


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-hold-transient-741.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Prior isolated phase receipt differs")
    rows=[]
    for mask,ron,smooth in itertools.product(MASKS,RON,SMOOTH):
        actual=observe(mask,ron,smooth);want=reference(mask,ron,smooth)
        err=float(np.max(abs(actual-want)))
        rows.append({"forced_transfer_reset_discharge_mask":mask,"hypothetical_ron_ohm":ron,
                     "hypothetical_smooth_ohm":smooth,"actual_trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":err,"final_held_v":float(actual[-1,0]),"final_output_v":float(actual[-1,1]),
                     "pass":err<=LIMIT})
    mask=(True,False,False)
    mutation=float(np.max(abs(observe(mask,125.,0.,mutant=True)-reference(mask,125.,0.))))
    if mutation<=LIMIT:raise ValueError("Unseen concurrent discharge escaped")
    return {"scope":"BMC075_fixed_forced_switch_phase_matrix_no_actual_timing_claim",
            "prior_receipt_sha256":PRIOR,"rate_hz":RATE,"frames_per_case":FRAMES,
            "initial_capacitor_v":INITIAL,"diagnostic_reference_ohm":REF,"limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"always_discharge_mutant_error_v":mutation,
            "actual_reachable_switch_masks_qualified":False,"actual_comparator_and_switch_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
