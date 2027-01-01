"""PHRSR source A/B and clock output passive feedback, ideal conditional amplifier."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_visual_firmware import measure as visual
from scripts.spice_decks import ac_responses

PATHS=("AOUT","BOUT","CLK")
LOADS=(10000.,100000.,1000000.)
FREQS=(20,100,440,1000,1591.5494309189535,5000,10000,20000,60000)
PROBES=("amp","out")
LIMIT=1e-7

def deck(path,load,*,wrong=False):
    rows=[".netlist","Vdac drive 0 AC 1","Rground minus 0 100k","Rfeedback amp minus 100k",
          "Eamp amp 0 drive minus 1e9","Rseries amp out 1k",f"Rload out 0 {load:.17g}"]
    if path!="CLK" and not wrong:rows += ["Cfeedback amp minus 1n"]
    return "\n".join([*rows,".end",""])

def reference(path,load,f):
    feedback=100000/(1+2j*np.pi*f*100000*1e-9) if path!="CLK" else 100000
    gain=1+feedback/100000
    return gain,gain*load/(load+1000)

def measure(directory):
    v=visual(directory)
    if (v["visible_AOUT_BOUT_feedback_cap_F"],v["visible_CLK_feedback_cap_F"],
        v["visible_output_feedback_and_ground_resistor_ohm"],v["visible_output_series_resistor_ohm"])!=(1e-9,None,100000,1000):
        raise ValueError("Original DAC output visual boundary differs")
    conditions=list(itertools.product(PATHS,LOADS))
    results=ac_responses({str(i):deck(path,load)for i,(path,load)in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(path,load)in enumerate(conditions):
        for f,actual in zip(FREQS,results[str(i)]):
            expect=reference(path,load,f)
            err=float(max(abs(np.asarray(actual)-expect)))
            rows.append({"visible_path":path,"hypothetical_output_load_ohm":load,"frequency_Hz":f,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "independent_ideal_complex_V_per_V":[[z.real,z.imag]for z in expect],
                         "max_error_V_per_V":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck("AOUT",10000.,wrong=True)},(10000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference("AOUT",10000.,10000.))))
    if neg<=LIMIT:raise ValueError("Missing 1n feedback capacitor escaped")
    return {"scope":"original_PHRSR_DAC_outputs_forced_AC_ideal_noninverting_boundary",
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "feedback_RC_pole_Hz":1/(2*np.pi*100000*1e-9),
            "rows":rows,"missing_feedback_cap_error_V_per_V":neg,
            "source_LED_branch_and_DAC_output_impedance_qualified":False,"actual_TL072_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
