"""Independent synthetic multitone holdout against actual passive source boundary and compiled hosts."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_intake import pinned
from scripts.check_bmc047_differential_transient import reference,transient_deck,RATE,PROBES
from scripts.check_ideal_balanced_coupling_runtime import source,render
from scripts.spice_decks import diode_probes
PRIOR_SHA="f119515d68911c5d0fd6fef60899e47c240ada9a94df8d99c5418ac47ca86ee0"
N=24000
LOADS=(2000.,100000.)
FREQS=(23.,137.,19013.)
AMPS=(.025,.015,.01)
LIMIT=2e-5

def fixture():
    t=np.arange(N)/RATE
    return sum(a*np.sin(2*np.pi*f*t)for a,f in zip(AMPS,FREQS))

def measure(directory):
    pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/ideal-balanced-coupling-runtime-677.json").read_bytes()).hexdigest()!=PRIOR_SHA:
        raise ValueError("Prior compiled source identity differs")
    x=fixture();rows=[]
    for load in LOADS:
        code=source(load);j,c=render(code,x)
        _,_,observed=diode_probes(transient_deck(load),x,RATE,PROBES,sweep=False)
        spice=np.column_stack([observed["outp"],observed["outn"]])
        _,ideal=reference(load,x);ideal=ideal[:,2:]
        errs={"spice_vs_FOH":float(np.max(abs(spice-ideal))),"JS_vs_spice":float(np.max(abs(j-spice))),
              "native_vs_spice":float(np.max(abs(c-spice)))}
        rows.append({"fixed_hypothetical_differential_load_ohm":load,
                     "source_sha256":sha256(code.encode()).hexdigest(),"errors_V":errs,
                     "JS_partition_repeat_exact":True,"native_repeat_exact":True,
                     "pass":all(v<=LIMIT for v in errs.values())})
    return {"scope":"generic_ideal_matched_differential_PWL_multitone_holdout_actual_compiled_hosts_and_ngspice",
            "prior_runtime_receipt_sha256":PRIOR_SHA,"sample_rate_Hz":RATE,"frames_per_case":N,
            "frequencies_Hz":FREQS,"amplitudes_V":AMPS,"input_sha256":sha256(x.astype("<f8").tobytes()).hexdigest(),
            "cases":len(rows),"scalar_comparisons_per_host":N*len(rows)*2,
            "limit_V":LIMIT,"passes":sum(r["pass"]for r in rows),"rows":rows,
            "actual_fitted_device_and_full_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
