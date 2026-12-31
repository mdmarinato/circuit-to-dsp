"""Four-port small-signal terminal impedance with explicit bench loads.

An isolated synthetic current stimulus is not a second operational bus
driver. Open switch port sees only the specified fixture load. Closed
output impedance is a separate result of the translated finite macro.
No physical bus contention, hotplug or switch impedance inference.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_ideal import signal_rows,source_review,audit,STATES,SOURCE_OHMS,LOADS
from scripts.check_len_bus_driver_vendor import model_bytes,TL074_SHA,translate_linear_poly,ac_responses

FREQS=(20,1000,20000,40000)
PORTS=("cvfront","buscv","gatefront","busgate")
PROBES=PORTS+("cvbusbuffer","gatebusbuffer","incv","ingate")
CURRENT=1e-6
IDEAL_A=1e8
IDEAL_LIMIT_OHM=1e-4


def deck(mask,closed,rs,rail,port,model=None):
    if port not in PORTS:raise ValueError("Unknown terminal injection.")
    rows=signal_rows(mask,closed,0,rs,model=model is not None,rail=rail)
    # Disable the pre-existing independent AC signal. Keep its explicit
    # source resistance, all contacts, DC zero and the exact bench loads.
    rows=[v[:-1]+"0" if v.startswith("Vinput") and v.endswith("AC 1") else v for v in rows]
    rows.append(f"Ibench 0 {port} AC {CURRENT:.17g}")
    if model is not None:rows.append(model.strip())
    return "\n".join([*rows,".end",""])


def expected_loaded(port,closed):
    load=LOADS[PORTS.index(port)]
    if port in ("buscv","busgate") and not closed:return float(load)
    r=270/(IDEAL_A+1)
    return r*load/(r+load)


def pair(z):return [float(z.real),float(z.imag)]


def measure(directory,model_path):
    audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),STATES,(False,True),SOURCE_OHMS,PORTS))
    ide=ac_responses({str(i):deck(mask,closed,rs,rail,port) for i,(rail,mask,closed,rs,port) in enumerate(cases)},
                     FREQS,probes=PROBES)
    fin=ac_responses({str(i):deck(mask,closed,rs,rail,port,model) for i,(rail,mask,closed,rs,port) in enumerate(cases)},
                     FREQS,probes=PROBES)
    rows=[]
    for i,(rail,mask,closed,rs,port) in enumerate(cases):
        ix=PORTS.index(port);load=LOADS[ix];open_terminal=port in ("buscv","busgate") and not closed
        x=np.asarray(ide[str(i)])/CURRENT;y=np.asarray(fin[str(i)])/CURRENT
        z=x[:,ix];zf=y[:,ix];ideal=expected_loaded(port,closed)
        for k,f in enumerate(FREQS):
            row={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,"injected_port":port,"frequency_hz":f,
                 "ideal_expected_loaded_ohm":ideal,"ideal_measured_loaded_ohm":pair(z[k]),"translated_loaded_ohm":pair(zf[k]),
                 "ideal_error_ohm":float(abs(z[k]-ideal)),"ideal_pass":bool(abs(z[k]-ideal)<=IDEAL_LIMIT_OHM),
                 "translated_cross_probe_ohm":{n:pair(y[k,j]) for j,n in enumerate(PROBES) if j!=ix},
                 "open_terminal":open_terminal}
            if open_terminal:
                row.update(translated_open_load_error_ohm=float(abs(zf[k]-load)),
                           translated_open_isolation_v=float(np.max(abs(np.delete(y[k,:],ix)))*CURRENT),
                           deembedded_output_ohm=None)
            else:
                adm=1/zf[k]-1/load if abs(zf[k])>1e-15 else 0
                row["deembedded_output_ohm"]=pair(1/adm) if abs(adm)>1e-15 else None
            rows.append(row)
    return {"scope":"isolated_small_signal_terminal_impedance_ideal_and_translated_TL074_only","frequency_hz":FREQS,
            "injected_current_a":CURRENT,"bench_load_ohm":LOADS,"ports":PORTS,"probes":PROBES,
            "ideal_limit_ohm":IDEAL_LIMIT_OHM,"cases_each_model":len(cases),"AC_probe_observations_each_model":len(cases)*len(FREQS)*len(PROBES),
            "results":rows,"open_port_has_no_deembedded_source_impedance_claim":True,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"bus_interaction_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
