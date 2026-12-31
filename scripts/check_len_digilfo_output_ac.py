"""Actual translated TL074 original three-lane transfer and shared reference cross-talk."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_analog_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
LOADS=(10000,100000,1000000)
DRIVES=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
FREQS=(.06,1,10,100,220,1000,5000,20000,60000)
PROBES=("vref","out1","out2","out3")
DB_LIMIT=.1
PHASE_LIMIT=2.
ZERO_LIMIT=1e-6

def deck(model,load,drive):
    rows=[".netlist","Vreg v5 0 5","Vplus vp 0 12","Vminus vn 0 -12","R5 v5 refplus 10k","R7 refplus 0 20k","Xreference refplus vref vp vn vref TL074"]
    for i,d in enumerate(drive,1):
        rows.extend([f"Vdac{i} dac{i} 0 DC 2.048 AC {d:.17g}",f"Rinput{i} dac{i} plus{i} 47k",f"Cfilter{i} plus{i} 0 3.3n",
                     f"Rref{i} vref minus{i} 20k",f"Rfb{i} amp{i} minus{i} 30k",
                     f"Xamp{i} plus{i} minus{i} vp vn amp{i} TL074",f"Rout{i} amp{i} out{i} 1k",f"Rload{i} out{i} 0 {load}"])
    return "\n".join([*rows,model.strip(),".end",""])

def reference(load,drive,f):
    h=2.5/(1+2j*np.pi*f*47000*3.3e-9)*load/(load+1000)
    return (0j,*(x*h for x in drive))

def measure(directory,model_path):
    t=topology(directory);orig=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(orig)
    if len(t["output_lanes"])!=3:raise ValueError("Original analog lanes differ")
    cases=list(itertools.product(LOADS,DRIVES));data=ac_responses({str(i):deck(model,*x)for i,x in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(l,d)in enumerate(cases):
        for f,obs in zip(FREQS,data[str(i)]):
            for n,z,w in zip(PROBES,obs,reference(l,d,f)):
                row={"forced_output_load_ohm":l,"forced_DAC_AC_lane_V":d,"frequency_hz":f,"node":n,
                     "actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)]}
                if abs(w)<1e-9:
                    e=float(abs(z));row.update(zero_target=True,absolute_error_V=e,**{"pass":e<=ZERO_LIMIT})
                else:
                    ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
                rows.append(row)
    return {"scope":"actual_translated_TL074_original_three_lane_AC_and_shared_reference_residuals",
            "model_sha256":TL074_SHA,"forced_DAC_DC_bias_V":2.048,"forced_regulator_V":5.,"gain_limit_db":DB_LIMIT,
            "phase_limit_deg":PHASE_LIMIT,"zero_limit_V":ZERO_LIMIT,"rows":rows,"observations":len(rows),"passes":sum(x["pass"]for x in rows),
            "actual_DAC_output_impedance_verified":False,"actual_shared_package_coupling_qualified":False,
            "exact_packaged_TL074BCN_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
