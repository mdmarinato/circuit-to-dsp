"""Hypothetical coupling-capacitance imbalance, matched source nominal not overwritten."""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_intake import pinned
from scripts.check_bmc047_differential_boundary import deck,reference,FREQS,PROBES,CAPS
from scripts.spice_decks import ac_responses

PREVIOUS_SHA="56b5b9da0dba27dc028cfc28befa59fa609aa6e59784b2553ebfa44ad9bd0736"
CAP_CASES=(CAPS,((8e-6,12e-6),(8e-6,12e-6)),((8e-6,8e-6),(12e-6,12e-6)),((12e-6,12e-6),(8e-6,8e-6)))
DRIVES=((1.,-1.),(1.,1.))
LOADS=(2000.,10000.)
SHUNTS=(100000.,100000.)
LIMIT=1e-8

def measure(directory):
    pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc047-differential-boundary-673.json").read_bytes()).hexdigest()!=PREVIOUS_SHA:
        raise ValueError("Prior nominal source boundary differs")
    conditions=list(itertools.product(CAP_CASES,DRIVES,LOADS))
    measured=ac_responses({str(i):deck(drive,load,SHUNTS,caps)for i,(caps,drive,load)in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(caps,drive,load)in enumerate(conditions):
        for f,actual in zip(FREQS,measured[str(i)]):
            want=reference(drive,load,SHUNTS,f,caps)
            err=float(max(abs(np.asarray(actual)-want)))
            diff=actual[2]-actual[3];common=(actual[2]+actual[3])/2
            rows.append({"hypothetical_caps_F":caps,"forced_driver_pair":drive,"hypothetical_differential_load_ohm":load,
                         "frequency_Hz":f,"actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "independent_complex_V_per_V":[[z.real,z.imag]for z in want],
                         "differential_magnitude_V_per_V":float(abs(diff)),"common_magnitude_V_per_V":float(abs(common)),
                         "max_error":err,"pass":err<=LIMIT})
    nominal=reference((1.,1.),2000.,SHUNTS,20)
    mismatched=reference((1.,1.),2000.,SHUNTS,20,CAP_CASES[2])
    mutation=float(max(abs(nominal-mismatched)))
    if mutation<=LIMIT:raise ValueError("Unequal capacitors indistinguishable from matched")
    return {"scope":"BMC047_nominal_and_explicit_hypothetical_series_capacitance_imbalance",
            "prior_nominal_receipt_sha256":PREVIOUS_SHA,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "limit":LIMIT,"rows":rows,"matched_substitution_detected_V_per_V":mutation,
            "hypothetical_8uF_12uF_values_not_measured_or_claimed_tolerance":True,
            "actual_polarized_cap_bias_ESR_and_leakage_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
