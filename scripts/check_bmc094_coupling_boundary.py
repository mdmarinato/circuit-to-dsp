"""Original parallel coupling legs with explicitly grounded hypothetical loads."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.spice_decks import ac_responses

PRIOR = "274b04a208af613c4160011bdcf5f273aa9b77c26db8c410c36a8467846b6088"
FREQS = (1, 5, 10, 20, 100, 1000, 10000, 20000)
LOADS = (600., 2000., 10000., 100000.)
SHUNTS = ((100000., 100000.), (100000., 10000.), (10000., 100000.))
DRIVES = ((1., -1.), (1., 1.), (1., 0.))
PROBES = ("outp", "outn")
LIMIT = 1e-8
C1, C2 = 10e-6, 10e-9


def deck(drive, load, shunts, *, mutant=False):
    lines = [".netlist"]
    for suffix, v, shunt in zip(("p","n"), drive, shunts):
        lines += [f"Vdrive{suffix} src{suffix} 0 AC {abs(v):.17g} {180 if v < 0 else 0}",
                  f"Rseries{suffix} src{suffix} c{suffix} 100"]
        if mutant:
            lines += [f"C1{suffix} c{suffix} mid{suffix} {C1:.17g}",
                      f"C2{suffix} mid{suffix} out{suffix} {C2:.17g}",
                      f"Rdiagnostic{suffix} mid{suffix} 0 1e12"]
        else:
            lines += [f"C1{suffix} c{suffix} out{suffix} {C1:.17g}",
                      f"C2{suffix} c{suffix} out{suffix} {C2:.17g}"]
        lines += [f"Rshunt{suffix} out{suffix} 0 {shunt:.17g}"]
    return "\n".join(lines+[f"Rdiff outp outn {load:.17g}", ".end", ""])


def reference(drive, load, shunts, hz):
    y = 1/(100+1/(2j*np.pi*hz*(C1+C2)))
    d = 1/load
    sp,sn = (1/s for s in shunts)
    matrix = np.array([[y+sp+d,-d],[-d,y+sn+d]], dtype=complex)
    return np.linalg.solve(matrix, np.array(drive,dtype=complex)*y)


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc094-intake-709.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source receipt differs")
    conditions = list(itertools.product(DRIVES, LOADS, SHUNTS))
    values = ac_responses({str(i):deck(*c) for i,c in enumerate(conditions)}, FREQS, probes=PROBES)
    rows = []
    for i,(drive,load,shunts) in enumerate(conditions):
        for hz,actual in zip(FREQS, values[str(i)]):
            want = reference(drive,load,shunts,hz)
            err = float(max(abs(np.asarray(actual)-want)))
            diff,cm = actual[0]-actual[1], (actual[0]+actual[1])/2
            rows.append({"forced_drive":drive,"load_ohm":load,"side_shunts_ohm":shunts,"frequency_hz":hz,
                         "actual":[[z.real,z.imag] for z in actual],
                         "expected":[[z.real,z.imag] for z in want],
                         "differential":[diff.real,diff.imag],"common_mode":[cm.real,cm.imag],
                         "max_error":err,"pass":err<=LIMIT})
    a = ac_responses({"mutant":deck(DRIVES[0],2000.,SHUNTS[0],mutant=True)},(20,),probes=PROBES)["mutant"][0]
    negative = float(max(abs(np.asarray(a)-reference(DRIVES[0],2000.,SHUNTS[0],20))))
    if negative <= LIMIT:
        raise ValueError("Series-capacitor substitution escaped")
    return {"scope":"BMC094_original_parallel_coupling_legs_forced_ideal_AC",
            "prior_receipt_sha256":PRIOR,"probes":PROBES,"limit":LIMIT,
            "parallel_equivalent_f":C1+C2,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "series_instead_of_parallel_error":negative,
            "pure_differential_DC_reference_missing":True,
            "physical_ground_return_and_connector_qualified":False,
            "actual_capacitor_ESR_leakage_and_phantom_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__ == "__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
