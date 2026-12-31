"""Actual isolated TI TL072 macro under forced source and rail boundaries."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_forced_signal import audit,passive_lines,reference,LOADS,FREQS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_noise_sh_wire_graph import measure as literal_graph
RAILS=(11,12)
LIMIT_DB=.1
LIMIT_DEG=2.

def deck(model,white,pink,rail):
    return "\n".join([".netlist",*passive_lines(white,pink),f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                      "Xa 0 minusone vp vn ampa TL072","Xb 0 minustwo vp vn pink TL072",model.strip(),".end",""])

def measure(directory,model_path):
    audit(directory);g=literal_graph(directory)["graph"]["pin_partitions"]
    rail_names={}
    for part in g:
        for pin in part["pins"]:
            if pin["reference"]=="U2"and pin["pin"]in ("4","8"):
                rail_names[pin["pin"]]=sorted({v["name"]for v in part["labels"]})
    if rail_names!={"4":["-12VA"],"8":["+12VA"]}:raise ValueError("Original U2 supply symbols differ")
    original=model_bytes(model_path,TL072_SHA)
    try:
        ac_responses({"raw":deck(original,100000,100000,12)},(1000,),probes=PROBES)
        raw="observed_not_independently_qualified"
    except ValueError:raw="original_execution_refused"
    model=translate_linear_poly(original)
    cases=list(itertools.product(LOADS,LOADS,RAILS));results=ac_responses({str(i):deck(model,*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(white,pink,rail) in enumerate(cases):
        for f,obs in zip(FREQS,results[str(i)]):
            for node,z,w in zip(PROBES,obs,reference(white,pink,f)):
                ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append({"white_load_ohm":white,"pink_load_ohm":pink,"forced_symmetrical_rail_V":rail,
                             "frequency_hz":f,"node":node,"actual_complex":[z.real,z.imag],
                             "ideal_complex":[float(w.real),float(w.imag)],"error_db":db,"error_deg":deg,
                             "pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
    return {"scope":"actual_isolated_translated_TI_TL072_forced_linear_output_signal_only","model_sha256":TL072_SHA,
            "original_attempt":raw,"literal_U2_supply_names":rail_names,"gain_limit_db":LIMIT_DB,"phase_limit_deg":LIMIT_DEG,"observations":len(rows),
            "passes":sum(x["pass"]for x in rows),"rows":rows,
            "exact_packaged_TL072BCP_qualified":False,"original_supply_network_qualified":False,
            "noise_generator_and_spectrum_qualified":False,"external_panel_routing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
