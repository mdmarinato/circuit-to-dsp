"""Actual translated TL074 three-lane DC output with documented nominal DAC forcing."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_analog_topology import measure as topology
from scripts.check_len_digilfo_dac_codes import decode
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
CODES=((0,2048,4095),(4095,0,2048),(2048,4095,0),(0,0,0),(4095,4095,4095))
LOADS=(10000,100000,1000000)
SUPPLIES=(4.9,5.,5.1)
PROBES=("vref","out1","out2","out3")
LIMIT=.02

def deck(model,code,load,supply,wrong=False):
    rows=["DigiLFO original isolated DAC-code output DC",f"Vreg v5 0 {supply:.17g}","Vplus vp 0 12","Vminus vn 0 -12",
          "R5 v5 refplus 10k","R7 refplus 0 20k","Xreference refplus vref vp vn vref TL074"]
    for i,c in enumerate(code,1):
        _,mv=decode((0x9000 if i==2 else 0x1000)|c,i)
        rows.extend([f"Vdac{i} dac{i} 0 {mv/1000:.17g}",f"Rinput{i} dac{i} plus{i} 47k",f"Cfilter{i} plus{i} 0 3.3n",
                     f"Rref{i} vref minus{i} 20k",f"Rfb{i} amp{i} minus{i} {60000 if wrong and i==1 else 30000}",
                     f"Xamp{i} plus{i} minus{i} vp vn amp{i} TL074",f"Rout{i} amp{i} out{i} 1k",f"Rload{i} out{i} 0 {load}"])
    return [*rows,*model.strip().splitlines(),".op",".end"]

def reference(code,load,supply):
    ref=supply*2/3;scale=load/(load+1000)
    return np.asarray([ref,*[(2.5*c/1000-1.5*ref)*scale for c in code]])

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_len_digilfo_output_dc","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,model_path):
    t=topology(directory)
    if len(t["output_lanes"])!=3:raise ValueError("Original three output lanes differ")
    orig=model_bytes(model_path,TL074_SHA);m=translate_linear_poly(orig);rows=[]
    for c,l,s in itertools.product(CODES,LOADS,SUPPLIES):
        o=run(deck(m,c,l,s));want=reference(c,l,s);e=float(max(abs(np.asarray(o["values"])-want)))
        rows.append({"forced_nominal_DAC_codes":c,"forced_output_load_ohm":l,"forced_regulator_V":s,
                     "actual_V":o["values"],"independent_DC_V":want.tolist(),"max_error_V":e,"pass":e<=LIMIT,"warnings":o["warnings"]})
    wrong=run(deck(m,CODES[0],100000,5.,True))
    neg=float(max(abs(np.asarray(wrong["values"])-reference(CODES[0],100000,5.))))
    if neg<=LIMIT or not all(r["pass"]for r in rows):raise ValueError("Original output DC comparison or negative control failed")
    return {"scope":"actual_translated_TL074_original_three_output_DC_with_nominal_DAC_code_forcing","model_sha256":TL074_SHA,
            "nominal_DAC_equation_from_CP574":True,"conditional_supply_values_V":SUPPLIES,"conditional_loads_ohm":LOADS,
            "limit_V":LIMIT,"rows":rows,"cases":len(rows),"observations":len(rows)*len(PROBES),"passes":sum(r["pass"]for r in rows),
            "wrong_first_feedback_resistor_difference_V":neg,"nominal_unloaded_full_scale_endpoints_V":[-5.,5.2375],
            "actual_DAC_reference_and_regulator_loaded_output_qualified":False,"exact_packaged_TL074BCN_qualified":False,
            "physical_panel_mating_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original directory and exact macro")
