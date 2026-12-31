"""Actual isolated authored mute RC, not a JFET switching model."""
import argparse,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_topology import measure as topology
from scripts.spice_decks import ac_responses
FREQS=(1,6.631455962,10,100,1000,20000)
R=240000;C=100e-9;LIMIT=1e-10
def deck(r,c):
    return f".netlist\nRmute in mute {r:.17g}\nCmute mute 0 {c:.17g}\n.end\n"
def target(r,c):return 1/(1+2j*np.pi*np.asarray(FREQS)*r*c)
def measure(directory):
    row=topology(directory)
    by={v["ref"]:v for v in row["ledger"]}
    for ch in row["channels"]:
        r,c=map(by.get,ch["mute_RC"])
        if r["value"]!="240K" or c["value"]!="100N" or r["contacts"]["2"]!=c["contacts"]["1"] or c["contacts"]["2"]!="GND":
            raise ValueError("Original isolated mute RC differs.")
    # Collector fixed as ideal independent stimulus; both JFET gate
    # currents and their nonlinear coupling omitted, not asserted zero.
    decks={str(ch["channel"]):deck(R,C) for ch in row["channels"]}
    decks.update(wrong_resistance=deck(R/10,C),wrong_capacitance=deck(R,C/10))
    actual=ac_responses(decks,FREQS,probes=("mute",))
    rows=[]
    for k,values in actual.items():
        v=np.asarray(values)[:,0];error=float(np.max(abs(v-target(R,C))))
        rows.append({"case":k,"actual_complex_v":[[float(z.real),float(z.imag)] for z in v],"max_complex_error_v":error,"pass":error<=LIMIT})
    return {"scope":"actual_isolated_mute_RC_fixed_ideal_collector_boundary_only","resistance_ohm":R,"capacitance_f":C,"time_constant_s":R*C,
        "frequencies_hz":FREQS,"limit_v":LIMIT,"rows":rows,"actual_PNP_collector_qualified":False,"actual_JFET_gate_load_qualified":False,
        "click_free_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
