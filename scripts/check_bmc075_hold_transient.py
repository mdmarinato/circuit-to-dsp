"""Forced RC phases of the visible hold network, initialized capacitor voltages."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
from scripts.check_super_vcas_slider_cv import segment

PRIOR="d8ee63edb75855c041ad74088e8f73181219e6c5539a572d1babe0ae63b4d563"
RATE=1000000
FRAMES=4096
CAP=.1e-6
RON=(125.,400.)
SMOOTH=(0.,50000.,500000.)
LIMIT=2e-5


def deck(role,ron,held,out,smooth=0.):
    lines=[".netlist","C1 held 0 .1u","C2 output 0 .1u",
           f".ic V(held)={held:.17g} V(output)={out:.17g}"]
    # A tiny explicitly diagnostic voltage reference makes the unconnected
    # other capacitor in reset/discharge observable at DC, not an added source net.
    if role=="transfer":
        lines += [f"Rswitch held middle {ron:.17g}",segment("smooth","middle","output",smooth)]
    elif role=="reset":
        lines += [f"Rreset held 0 {ron:.17g}","Rdiagnostic output 0 1e12"]
    elif role=="discharge":
        lines += ["Rdischarge output mid 10k",f"Rswitch1 mid mid2 {ron:.17g}",
                  f"Rswitch2 mid2 0 {ron:.17g}","Rdiagnostic held 0 1e12"]
    else:raise ValueError("Unknown imposed phase")
    return "\n".join(lines+[".end",""])


def reference(role,ron,held,out,smooth=0.):
    t=np.arange(FRAMES)/RATE
    if role=="transfer":
        tau=(ron+smooth)*CAP/2
        avg=(held+out)/2;diff=(held-out)/2*np.exp(-t/tau)
        return tau,np.column_stack([avg+diff,avg-diff])
    if role=="reset":
        tau=ron*CAP
        return tau,np.column_stack([held*np.exp(-t/tau),out*np.exp(-t/(1e12*CAP))])
    if role=="discharge":
        tau=(10000+2*ron)*CAP
        return tau,np.column_stack([held*np.exp(-t/(1e12*CAP)),out*np.exp(-t/tau)])
    raise ValueError("Unknown imposed phase")


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-switch-current-budget-740.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact prior current budget differs")
    conditions=[("transfer",ron,h,o,s)for ron,(h,o),s in itertools.product(RON,((10.,0.),(0.,10.)),SMOOTH)]
    conditions += [(role,ron,h,o,0.)for role,ron,(h,o)in itertools.product(
                   ("reset","discharge"),RON,((10.,5.),(1.,.5)))]
    rows=[]
    stimulus=np.zeros(FRAMES)
    for role,ron,h,o,s in conditions:
        _,_,obs=diode_probes(deck(role,ron,h,o,s),stimulus,RATE,("held","output"),sweep=False)
        actual=np.column_stack([obs["held"],obs["output"]])
        tau,want=reference(role,ron,h,o,s)
        error=float(np.max(abs(actual-want)))
        charge=float(np.max(abs(np.sum(actual,axis=1)-(h+o)))) if role=="transfer"else None
        rows.append({"role":role,"hypothetical_ron_ohm":ron,"initial_held_v":h,"initial_output_v":o,
                     "hypothetical_smooth_ohm":s,"tau_s":tau,"actual_trace_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                     "max_error_v":error,"transfer_sum_charge_voltage_error":charge,
                     "pass":error<=LIMIT and (charge is None or charge<=LIMIT)})
    return {"scope":"BMC075_conditional_initialized_hold_capacitors_fixed_RC_phase_transient",
            "prior_receipt_sha256":PRIOR,"rate_hz":RATE,"frames_per_case":FRAMES,
            "cap_f":CAP,"limit_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "inactive_other_cap_diagnostic_reference_ohm":1e12,
            "actual_switch_phase_timing_qualified":False,"actual_capacitor_and_12v_ron_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
