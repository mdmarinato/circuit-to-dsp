"""Original RATE/DC 10K pot and 100nF ADC input network, conditional loads."""
import argparse,itertools,json,re,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_visual_firmware import measure as visual
from scripts.check_super_phrsr_intake import pinned
from scripts.check_super_scanner_parts import part_documents
from scripts.check_super_svfs_v2164 import page
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses

POTS=(8000.,10000.,12000.)
FRACTIONS=(0.,.25,.5,.75,1.)
LOADS=(None,100000.,1000000.)
FREQS=(20,100,440,636.6197723675814,1000,5000,10000,20000)
LIMIT=1e-8

def deck(pot,f,load,*,wrong=False):
    rows=[".netlist","Vdrive ref 0 AC 1",segment("top","ref","wiper",pot*(1-f)),
          segment("bottom","wiper","0",pot*f),"Cfilter wiper 0 "+("10n" if wrong else "100n")]
    if load is not None:rows+=[f"Rforced wiper 0 {load:.17g}"]
    return "\n".join([*rows,".end",""])

def reference(pot,f,load,freq):
    if f==0:return 0j
    if f==1:return 1+0j
    z=1/(1/(pot*f)+(0 if load is None else 1/load)+2j*np.pi*freq*100e-9)
    return z/(pot*(1-f)+z)

def measure(directory,part_dir):
    v=visual(directory);pinned(directory)
    docs=part_documents(part_dir)
    t=page(part_dir/"P0915N.pdf",8,8)
    if not re.search(r"P0915N-\s*EC15BR10K",t):raise ValueError("Exact 10K orderable is absent from archived datasheet")
    if v["firmware_ADC_buffer_indices"]!={"DC":0,"RATE":1}:raise ValueError("Original control roles changed")
    cond=list(itertools.product(POTS,FRACTIONS,LOADS))
    measured=ac_responses({str(i):deck(*values)for i,values in enumerate(cond)},FREQS,probes=("ref","wiper"))
    rows=[]
    for i,(pot,f,load) in enumerate(cond):
        for freq,actual in zip(FREQS,measured[str(i)]):
            if abs(actual[0]-1)>LIMIT:raise ValueError("Forced ADC reference stimulus missing")
            actual=actual[1];want=reference(pot,f,load,freq)
            err=float(abs(actual-want))
            rows.append({"total_pot_ohm":pot,"electrical_fraction_from_ground":f,"hypothetical_ADC_load_ohm":load,
                         "frequency_Hz":freq,"actual_complex_V_per_V":[actual.real,actual.imag],
                         "ideal_complex_V_per_V":[want.real,want.imag],"max_error_V_per_V":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(10000,.5,None,wrong=True)},(1000,),probes=("wiper",))["wrong"][0][0]
    neg=float(abs(wrong-reference(10000,.5,None,1000.)))
    if neg<=LIMIT:raise ValueError("Wrong source 100nF escaped")
    bad_stimulus=ac_responses({"bad":deck(10000,.5,None).replace("Vdrive ref 0 AC 1","Vdrive ref 0 AC 0")},(1000,),probes=("ref","wiper"))["bad"][0][0]
    if abs(bad_stimulus-1)<=LIMIT:raise ValueError("Malformed stimulus mutation escaped")
    return {"scope":"PHRSR_original_RATE_DC_panel_RC_with_conditional_static_ADC_loads",
            "archived_exact_10K_pot_document":docs["P0915N.pdf"],
            "source_pot_nominal_ohm":10000,"source_family_taper":"B linear","source_family_tolerance_fraction":.2,
            "source_RC_cap_F":100e-9,"nominal_unloaded_midpoint_Thevenin_resistance_ohm":2500,
            "nominal_unloaded_midpoint_pole_Hz":1/(2*np.pi*2500*100e-9),
            "cases":len(rows),"passes":sum(r["pass"]for r in rows),"limit":LIMIT,
            "rows":rows,"wrong_10nF_error_V_per_V":neg,"bad_stimulus_detected":True,
            "actual_ADC_switching_sample_capacitance_and_aperture_qualified":False,
            "actual_rotary_position_and_end_resistance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--part-docs",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.part_docs),sort_keys=True,separators=(",",":"),allow_nan=False))
