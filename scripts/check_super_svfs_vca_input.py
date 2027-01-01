"""Original visible VCA input compensation, explicitly forced signal-port loads."""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.spice_decks import ac_responses
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
LOADS=(100,1000,10000,100000)
PROBES=("vcain","captop")
LIMIT=1e-8

def deck(load,wrong=False):
    return "\n".join([".netlist","Vdrive drive 0 AC 1","Rfeed drive vcain 30k","Cfeed drive vcain 10p",
                      f"Rstab vcain captop {'500'if wrong else '510'}","Cstab captop 0 560p",
                      f"Rforced_input vcain 0 {load}",".end",""])

def reference(load,freq):
    s=2j*np.pi*freq;zfeed=1/(1/30000+s*10e-12);zc=1/(s*560e-12)
    zsh=510+zc;z=1/(1/load+1/zsh)
    vin=z/(zfeed+z)
    return (vin,vin*zc/zsh)

def measure(directory):
    t=visual(directory);v=t["visible_topology_values"]
    if (v["VCA_input_each_series_ohm"],v["VCA_input_parallel_cap_F"],v["VCA_input_shunt_series_ohm"],v["VCA_input_shunt_series_cap_F"])!=(30000,10e-12,510,560e-12):
        raise ValueError("Original visible VCA input network differs")
    data=ac_responses({str(i):deck(l)for i,l in enumerate(LOADS)},FREQS,probes=PROBES);rows=[]
    for i,l in enumerate(LOADS):
        for f,vals in zip(FREQS,data[str(i)]):
            want=reference(l,f)
            error=float(max(abs(np.asarray(vals)-want)))
            rows.append({"forced_signal_input_load_ohm":l,"frequency_hz":f,"actual_complex_V":[[z.real,z.imag]for z in vals],
                         "independent_complex_V":[[z.real,z.imag]for z in want],"input_current_A":[vals[0].real/l,vals[0].imag/l],
                         "max_error_V":error,"pass":error<=LIMIT})
    wrong=ac_responses({"wrong":deck(10000,True)},(60000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(10000,60000))))
    if neg<=LIMIT:raise ValueError("Manufacturer 500 ohm substituted for source 510 escaped")
    return {"scope":"original_visible_V2164_input_passive_compensation_with_explicit_signal_port_loads",
            "probes":PROBES,"limit_V":LIMIT,"cases":len(rows),"passes":sum(r["pass"]for r in rows),"rows":rows,
            "manufacturer_500_ohm_substitution_error_V":neg,"control_port_5k_not_assumed_as_signal_input_load":True,
            "actual_V2164_input_impedance_and_native_pin_mapping_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
