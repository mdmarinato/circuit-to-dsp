"""Conditional ideal forced dry/wet dual mix and output network."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts.spice_decks import ac_responses
FRACTIONS=(0.,.25,.5,.75,1.)
LOADS=(10000,100000,1000000)
DRIVES=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
PROBES=("mixone","mixtwo","outone","outtwo")
GAIN=1e9
LIMIT=1e-6

def passive_lines(f,load,drive,wrong=False):
    rows=[f"Vdry dry 0 AC {drive[0]}",f"Vwetone wetone 0 AC {drive[1]}",f"Vwettwo wettwo 0 AC {drive[2]}"]
    for lane in ("one","two"):
        r_d=f*100000;r_w=(1-f)*100000
        rows.extend([f"Rd{lane} dry mix{lane} {r_d}"if r_d else f"Vd{lane} dry mix{lane} 0",
                     f"Rw{lane} wet{lane} mix{lane} {r_w}"if r_w else f"Vw{lane} wet{lane} mix{lane} 0",
                     f"Rin{lane} mix{lane} minus{lane} {40000 if wrong and lane=='two'else 20000}",
                     f"Rfb{lane} amp{lane} minus{lane} 100k",f"Cfb{lane} amp{lane} minus{lane} 5.6p",
                     f"Cout{lane} amp{lane} cap{lane} 10u",f"Rshunt{lane} cap{lane} 0 100k",
                     f"Rout{lane} cap{lane} out{lane} 270",f"Rload{lane} out{lane} 0 {load}"])
    return rows

def deck(f,load,drive,wrong=False):
    rows=passive_lines(f,load,drive,wrong)
    rows.extend(f"Eamp{lane} amp{lane} 0 0 minus{lane} {GAIN:.17g}"for lane in("one","two"))
    return "\n".join([".netlist",*rows,".end",""])

def wiper(f,dry,wet):
    if f==0:return dry
    if f==1:return wet
    rd=f*1e5;rw=(1-f)*1e5
    return (dry/rd+wet/rw)/(1/rd+1/rw+1/20000)

def reference(f,load,drive,freq):
    mix=[wiper(f,drive[0],w)for w in drive[1:]]
    s=2j*np.pi*freq;rl=1/(1/100000+1/(load+270))
    h=-5/(1+s*100000*5.6e-12)*s*rl*10e-6/(1+s*rl*10e-6)*load/(load+270)
    return np.asarray([*mix,*(x*h for x in mix)])

def measure(directory):
    t=topology(directory)
    if t["mix_pot_taper"]!="LIN":raise ValueError("Source pot taper differs")
    cases=list(itertools.product(FRACTIONS,LOADS,DRIVES))
    data=ac_responses({str(i):deck(*x)for i,x in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(f,l,d)in enumerate(cases):
        for hz,obs in zip(FREQS,data[str(i)]):
            want=reference(f,l,d,hz)
            for n,z,w in zip(PROBES,obs,want):
                e=float(abs(z-w));rows.append({"conditional_electrical_wiper_fraction":f,"forced_output_load_ohm":l,
                    "forced_dry_wet_port_voltages":d,"frequency_hz":hz,"node":n,"actual_complex":[z.real,z.imag],
                    "ideal_complex":[float(w.real),float(w.imag)],"absolute_error":e,"pass":e<=LIMIT})
    wrong=ac_responses({"wrong":deck(.5,100000,DRIVES[2],True)},(1000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(.5,100000,DRIVES[2],1000))))
    if neg<=LIMIT or not all(x["pass"]for x in rows):raise ValueError("Original conditional mix or negative failed")
    return {"scope":"conditional_original_dual_gang_fixed_resistance_mix_output_with_ideal_buffers","BOM_taper":"LIN",
            "conditional_matched_gang_fraction_not_physical_angle_or_tracking":True,"limit":LIMIT,"ideal_amp_open_loop_gain":GAIN,
            "observations":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,"wrong_second_R16_times_two_max_difference":neg,
            "forced_dry_wet_output_impedance":0,"actual_ABE_wet_and_dry_source_loading_qualified":False,
            "actual_TL074BCN_qualified":False,"physical_pot_tracking_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
