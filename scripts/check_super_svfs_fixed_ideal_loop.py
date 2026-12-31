"""Visually reviewed SVFs channel A conditional linear fixed-current-gain loop."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.spice_decks import ac_responses
GAINS_DB=(-40,-20,0)
FRACTIONS=(0.,.25,.5,.75,1.)
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
PROBES=("hp","bp","lp","hpo","bpo","lpo")
LIMIT=1e-5

def p_ratio(f):
    if f==0:return 0.
    if f==1:return 1.
    bottom=1/(1/(f*100000)+1/10000)
    return bottom/(100000*(1-f)+bottom)

def coefficients(db,f):
    g=10**(db/20);a=g/(30000*220e-12);b=g*10e-12/220e-12;k=3.1*p_ratio(f)-.1
    return g,a,b,k,np.asarray([1+k*b+b*b,k*a+2*a*b,a*a])

def reference(db,f,hz):
    _,a,b,k,_=coefficients(db,f);t=a/(2j*np.pi*hz)+b
    hp=1/(1+t*t+k*t);bp=-t*hp;lp=t*t*hp
    return (hp,bp,lp,hp*100/101,bp*100/101,lp*100/101)

def deck(db,f,wrong=False):
    g=10**(db/20)
    rows=[".netlist","Vdrive drive 0 AC 1","Ri drive preminus 100k","Rf pre preminus 100k","Epre pre 0 0 preminus 1e9",
          "Rsum pre hpminus 100k","Rhp hp hpminus 100k","Rbp bp hpminus 1meg","Rlp lp hpminus 100k",
          "Ehp hp 0 hpplus hpminus 1e9",f"RresaTop bp hpplus {100000*(1-f):.17g}"if f<1 else "VresaTop bp hpplus 0",
          f"RresaBottom hpplus 0 {100000*f:.17g}"if f>0 else "VresaBottom hpplus 0 0","RresReturn hpplus 0 10k",
          "Rfeed1 hp in1 30k",f"Cfeed1 hp in1 {'20p'if wrong else '10p'}","Rstab1 in1 comp1 510","Cstab1 comp1 0 560p","Vsense1 in1 0 0",
          f"Fvca1 0 bpminus Vsense1 {g:.17g}","Cinteg1 bp bpminus 220p","Ebp bp 0 0 bpminus 1e9",
          "Rfeed2 bp in2 30k","Cfeed2 bp in2 10p","Rstab2 in2 comp2 510","Cstab2 comp2 0 560p","Vsense2 in2 0 0",
          f"Fvca2 0 lpminus Vsense2 {g:.17g}","Cinteg2 lp lpminus 220p","Elp lp 0 0 lpminus 1e9",
          "RoutH hp hpo 1k","RoutB bp bpo 1k","RoutL lp lpo 1k","RloadH hpo 0 100k","RloadB bpo 0 100k","RloadL lpo 0 100k"]
    return "\n".join([*rows,".end",""])

def measure(directory):
    t=visual(directory)
    if t["visible_channels"]["A"]["signal_path_units"]!=["U5.2","U5.1","U3.1","U5.4","U3.2","U5.3"]:raise ValueError("Original visible channel topology differs")
    cases=list(itertools.product(GAINS_DB,FRACTIONS));data=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(db,f)in enumerate(cases):
        g,a,b,k,poly=coefficients(db,f);poles=np.roots(poly);stable=bool(np.all(poles.real<0))
        observations=[]
        for hz,obs in zip(FREQS,data[str(i)]):
            want=reference(db,f,hz);error=float(max(abs(np.asarray(obs)-want)))
            observations.append({"frequency_hz":hz,"actual_complex_V":[[z.real,z.imag]for z in obs],"independent_complex_V":[[z.real,z.imag]for z in want],"max_error_V":error,
                                 "linear_reference_pass":error<=LIMIT})
        rows.append({"forced_nominal_gain_db":db,"conditional_RES_electrical_fraction":f,"loaded_resonance_ratio":p_ratio(f),"damping_coefficient":k,
                     "analytic_poles_rad_per_s":[[float(z.real),float(z.imag)]for z in poles],"conditional_stable":stable,
                     "observations":observations,"case_pass":stable and all(v["linear_reference_pass"]for v in observations)})
    wrong=ac_responses({"wrong":deck(-20,.5,True)},(1000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(-20,.5,1000))))
    if neg<=LIMIT:raise ValueError("Wrong source 10p capacitance escaped")
    return {"scope":"conditional_original_visible_SVFs_channel_A_linear_fixed_current_gain_ideal_loop",
            "forced_ideal_VCA_signal_input_virtual_ground":True,"VCA_gain_is_explicit_not_device_law":True,
            "conditional_RESA_total_ohm_from_repeated_BOM_value_not_native_mapping":100000,
            "resonance_zener_pair_assumed_open_for_linear_diagnostic":True,"ideal_opamp_gain":1e9,"explicit_jack_load_ohm":100000,
            "probes":PROBES,"limit_V":LIMIT,"rows":rows,"cases":len(rows),"case_passes":sum(v["case_pass"]for v in rows),
            "conditional_unstable_cases":sum(not v["conditional_stable"]for v in rows),
            "linear_reference_passes":sum(o["linear_reference_pass"]for v in rows for o in v["observations"]),
            "linear_reference_cases":len(rows)*len(FREQS),"wrong_first_feed_cap_error_V":neg,
            "actual_V2164_and_TL074PW_and_zener_models_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
