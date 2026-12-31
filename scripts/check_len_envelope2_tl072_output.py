"""Actual isolated output stage using pinned translated TI single-channel macro.

Both unresolved nominal value interpretations are separate diagnostics.
Ideal DAC drive, explicit loads and rails, no DAC/IC package/hardware claim.
"""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_output import VARIANTS,LOADS,FREQS,measure as prior_measure
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

LIMITS=(.1,2.)
RAILS=(12,15)

def deck(model,r,c,load,rail):
    return "\n".join([".netlist","Vdrive dac 0 AC 1",f"Rin dac plus {r}",f"Cfilter plus 0 {c:.17g}",
                      "Rground minus 0 47k","Rfeedback amp minus 47k",f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                      "Xamp plus minus vp vn amp TL072","Rseries amp output 51",f"Rload output 0 {load}",
                      model.strip(),".end",""])

def reference(r,c,load,f):
    plus=1/(1+2j*np.pi*f*r*c);return plus,2*plus*load/(load+51)

def measure(directory,model_path):
    prev=prior_measure(directory)
    if not prev["both_literal_channel_topologies_verified"]:raise ValueError("Source topology boundary missing.")
    original=model_bytes(model_path,TL072_SHA)
    try:
        ac_responses({"original":deck(original,*VARIANTS["literal_value"],100000,12)},(1000,),probes=("plus","output"))
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    translated=translate_linear_poly(original);cases=list(itertools.product(VARIANTS,LOADS,RAILS))
    decks={str(i):deck(translated,*VARIANTS[name],load,rail) for i,(name,load,rail) in enumerate(cases)}
    actual=ac_responses(decks,FREQS,probes=("plus","output"));rows=[]
    for i,(name,load,rail) in enumerate(cases):
        for f,data in zip(FREQS,actual[str(i)]):
            for node,z,t in zip(("filter_input","output_jack"),data,reference(*VARIANTS[name],load,f)):
                ratio=z/t;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append({"interpretation":name,"load_ohm":load,"rail_v":rail,"frequency_hz":f,"node":node,
                             "actual_complex":[float(z.real),float(z.imag)],"ideal_complex":[float(t.real),float(t.imag)],
                             "error_db":db,"error_deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]})
    return {"scope":"actual_isolated_translated_TL072_original_output_network_AC_only","model_sha256":TL072_SHA,
            "original_attempt":original_status,"limits_db_deg":LIMITS,"rows":rows,
            "DAC_actual_transfer_measured":False,"exact_packaged_TL072BCP_qualified":False,
            "installed_parts_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
