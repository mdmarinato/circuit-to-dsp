"""Actual forced-port small-signal VCO output stage AC diagnostic."""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_output_dc import CHANNELS,LOADS,deck as dc_deck,audit
from scripts.check_len_vco2131_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

FREQS=(20,100,440,1000,2000,5000,10000,20000,40000,60000)
LIMIT_DB=.1
LIMIT_DEG=2.


def deck(model,load):
    return dc_deck(model,load).replace("Isolated VCO output DC test",".netlist",1).replace("Vnorm norm 0 0","Vnorm norm 0 DC 0.5 AC 1").replace("out_","out")


def measure(directory,model_path):
    audit(topology(directory));original=model_bytes(model_path,TL074_SHA)
    probes=tuple("out"+ch for ch in CHANNELS)
    try:
        ac_responses({"original":deck(original,100000)},(1000,),probes=probes)
        status="original_observed_not_independently_qualified"
    except ValueError:status="original_execution_refused"
    model=translate_linear_poly(original)
    actual=ac_responses({str(load):deck(model,load) for load in LOADS},FREQS,probes=probes)
    rows=[]
    for load in LOADS:
        want=-10*load/(load+1000)
        for f,vec in zip(FREQS,actual[str(load)]):
            for ch,z in zip(CHANNELS,vec):
                ratio=z/want;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append({"load_ohm":load,"frequency_hz":f,"channel":ch,"ideal_normalized_gain":want,
                          "actual_complex":[float(z.real),float(z.imag)],"gain_error_db":db,"phase_error_deg":deg,
                          "pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
    return {"scope":"actual_translated_TL074_VCO_output_only_forced_small_signal_AC",
            "model_sha256":TL074_SHA,"raw_vendor_attempt":status,"forced_reference_v":2.5,"rail_v":12,
            "limit_db":LIMIT_DB,"limit_deg":LIMIT_DEG,"rows":rows,"observations":len(rows),
            "passes":sum(v["pass"] for v in rows),"audio_observations":sum(v["frequency_hz"]<=20000 for v in rows),
            "audio_passes":sum(v["pass"] and v["frequency_hz"]<=20000 for v in rows),
            "SSI2131_outputs_qualified":False,"SN74HCS74_output_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
