"""Original visible paired coupling capacitors and explicit differential/static load hypotheses."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_intake import measure as intake
from scripts.spice_decks import ac_responses

FREQS=(1,5,10,20,100,1000,10000,20000)
DIFF_LOADS=(600.,2000.,10000.,100000.)
SHUNTS=((None,None),(100000.,100000.),(100000.,10000.),(10000.,100000.))
DRIVES=((1.,-1.),(1.,1.),(1.,0.))
PROBES=("cp","cn","outp","outn")
LIMIT=1e-8
CAPS=((10e-6,10e-6),(10e-6,10e-6))

def deck(drive,load,shunts,caps=CAPS,*,single=False):
    rows=[".netlist"]
    for suffix,v,sh,c in zip(("p","n"),drive,shunts,caps):
        rows += [f"Vdrive{suffix} src{suffix} 0 AC {abs(v):.17g} {180 if v<0 else 0}"]
        if single:
            rows += [f"C1{suffix} src{suffix} c{suffix} {c[0]:.17g}"]
        else:
            rows += [f"C1{suffix} src{suffix} mid{suffix} {c[0]:.17g}",f"C2{suffix} mid{suffix} c{suffix} {c[1]:.17g}"]
        rows += [f"Rground{suffix} c{suffix} 0 10k",f"Rseries{suffix} c{suffix} out{suffix} 1k"]
        if sh is not None:rows += [f"Rload{suffix} out{suffix} 0 {sh:.17g}"]
    rows += [f"Rdiff outp outn {load:.17g}",".end",""]
    return "\n".join(rows)

def reference(drive,load,shunts,freq,caps=CAPS):
    y=[2j*np.pi*freq/(1/c[0]+1/c[1])for c in caps]
    g=1/10000;r=1/1000;d=1/load
    sp,sn=(0 if x is None else 1/x for x in shunts)
    a=np.array([[y[0]+g+r,0,-r,0],[0,y[1]+g+r,0,-r],
                [-r,0,r+sp+d,-d],[0,-r,-d,r+sn+d]],dtype=complex)
    return np.linalg.solve(a,np.array([y[0]*drive[0],y[1]*drive[1],0,0],dtype=complex))

def measure(directory):
    source=intake(directory)["manual_visible_template"]
    if (source["each_leg_back_to_back_capacitor_count"],source["each_capacitor_F"],
        source["each_leg_ground_reference_ohm"],source["each_leg_output_series_ohm"])!=(2,10e-6,10000,1000):
        raise ValueError("Original coupling template differs")
    conditions=list(itertools.product(DRIVES,DIFF_LOADS,SHUNTS))
    values=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(drive,load,shunts)in enumerate(conditions):
        for f,actual in zip(FREQS,values[str(i)]):
            want=reference(drive,load,shunts,f);err=float(max(abs(np.asarray(actual)-want)))
            differential=actual[2]-actual[3];common=(actual[2]+actual[3])/2
            rows.append({"forced_driver_pair":drive,"hypothetical_differential_load_ohm":load,
                         "hypothetical_side_shunts_ohm":shunts,"frequency_Hz":f,
                         "actual_complex_V_per_V":[[z.real,z.imag]for z in actual],
                         "independent_complex_V_per_V":[[z.real,z.imag]for z in want],
                         "differential_V_per_V":[differential.real,differential.imag],
                         "common_mode_V_per_V":[common.real,common.imag],"max_error":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(DRIVES[0],2000.,(None,None),single=True)},(20,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(DRIVES[0],2000.,(None,None),20.))))
    if neg<=LIMIT:raise ValueError("Single capacitor substitution escaped")
    return {"scope":"original_visible_BMC047_passive_differential_output_with_forced_ideal_driver_pair",
            "probes":PROBES,"limit":LIMIT,"cases":len(rows),"passes":sum(r["pass"]for r in rows),"rows":rows,
            "single_cap_instead_of_series_pair_error":neg,"series_pair_ideal_equivalent_F":5e-6,
            "actual_polarized_cap_bias_ESR_leakage_qualified":False,
            "actual_TL074_connector_and_phantom_tolerance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
