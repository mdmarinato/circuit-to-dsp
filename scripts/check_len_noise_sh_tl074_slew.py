"""Actual translated TL074 isolated conditional fixed-resistance slew."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_slew import audit,lines,reference,RESISTANCES,LOADS,FREQS,PROBES
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
RAILS=(11,12)
LIMIT_DB=.1
LIMIT_DEG=2.

def deck(model,r,load,rail):
    return "\n".join([".netlist",*lines(r,load),f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
                      "Xhold drive holdbuf vp vn holdbuf TL074","Xout slew ampout vp vn ampout TL074",
                      model.strip(),".end",""])

def measure(directory,model_path):
    audit(directory);g=graph(directory)["graph"]["pin_partitions"];rail_names={}
    for part in g:
        for p in part["pins"]:
            if p["reference"]=="U4"and p["pin"]in ("4","11"):
                rail_names[p["pin"]]=sorted({r["name"]for r in part["labels"]})
    if "+12V"not in rail_names.get("4",[])or "-12V"not in rail_names.get("11",[]):raise ValueError("Original U4 supply partition differs")
    original=model_bytes(model_path,TL074_SHA)
    try:
        ac_responses({"raw":deck(original,100000,100000,12)},(1000,),probes=PROBES)
        raw="observed_not_independently_qualified"
    except ValueError:raw="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product(RESISTANCES,LOADS,RAILS))
    results=ac_responses({str(i):deck(model,*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(r,l,rail) in enumerate(cases):
        for f,obs in zip(FREQS,results[str(i)]):
            for node,z,w in zip(PROBES,obs,reference(r,l,f)):
                ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                rows.append({"fixed_resistance_ohm":r,"load_ohm":l,"forced_symmetrical_rail_V":rail,
                    "frequency_hz":f,"node":node,"actual_complex":[z.real,z.imag],
                    "ideal_complex":[float(w.real),float(w.imag)],"error_db":db,"error_deg":deg,"pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
    return {"scope":"actual_translated_TI_TL074_conditional_fixed_resistance_slew_AC_only","model_sha256":TL074_SHA,
            "original_attempt":raw,"literal_U4_supply_names":rail_names,"gain_limit_db":LIMIT_DB,"phase_limit_deg":LIMIT_DEG,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,
            "exact_packaged_TL074BCN_qualified":False,"physical_angle_mapping_qualified":False,
            "actual_JFET_sample_hold_qualified":False,"external_mating_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
