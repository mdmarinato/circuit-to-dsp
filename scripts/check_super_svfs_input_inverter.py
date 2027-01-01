"""Visible original channel A U5.2 inverter with forced next summing boundary."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_lfo_analog_threshold import worker
from scripts.spice_decks import ac_responses
DC_PROBES=("summing","amp")
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
LOADS=(None,10000,100000,1000000)
DC_LIMIT=.01
DB_LIMIT=.1
PHASE_LIMIT=2.

def base(model,feedback=100000):
    return ["Rinput drive summing 100k",f"Rfeedback amp summing {feedback}","Rnext amp nextsum 100k",
            "Vplus vp 0 12","Vminus vn 0 -12","Xamp 0 summing vp vn amp TL074",*model.strip().splitlines()]

def dc_deck(model,v,next_v,wrong=False):
    return ["Original SVFs conditional U5.2",f"Vdrive drive 0 {v}",f"Vnext nextsum 0 {next_v}",
            *base(model,200000 if wrong else 100000),".op",".end"]

def ac_deck(model,load):
    extra=[]if load is None else [f"Rload amp 0 {load}"]
    return "\n".join([".netlist","Vdrive drive 0 AC 1","Vnext nextsum 0 0",*base(model),*extra,".end",""])

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_input_inverter","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074):
    t=visual(directory)
    if t["visible_channels"]["A"]["signal_path_units"][0]!="U5.2"or t["BOM_IC_orderables"]["U5"]!="TL074PW":raise ValueError("Original channel A inverter identity differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));dc=[];ac=[]
    for v,next_v in itertools.product((-5.,-2.,0.,2.,5.),(-2.,0.,2.)):
        actual=run(dc_deck(model,v,next_v));target=(0.,-v);err=float(max(abs(np.asarray(actual["values"])-target)))
        dc.append({"forced_input_V":v,"forced_next_summing_V":next_v,"actual_V":actual["values"],"independent_V":target,"max_error_V":err,"pass":err<=DC_LIMIT})
    data=ac_responses({str(i):ac_deck(model,l)for i,l in enumerate(LOADS)},FREQS,probes=("amp",))
    for i,l in enumerate(LOADS):
        for f,obs in zip(FREQS,data[str(i)]):
            z=obs[0];ratio=z/-1;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
            ac.append({"forced_additional_load_ohm":l,"frequency_hz":f,"actual_complex":[z.real,z.imag],"ideal_gain":-1,
                       "error_db":db,"error_deg":deg,"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
    wrong=run(dc_deck(model,2,0,True));neg=float(abs(wrong["values"][1]+2))
    if neg<1:raise ValueError("Wrong feedback escaped")
    return {"scope":"original_visually_reviewed_SVFs_channel_A_input_inverter_TL074_family_boundary","model_sha256":TL074_SHA,
            "dc_limit_V":DC_LIMIT,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"dc_rows":dc,"ac_rows":ac,
            "dc_cases":len(dc),"dc_passes":sum(v["pass"]for v in dc),"ac_cases":len(ac),"ac_passes":sum(v["pass"]for v in ac),
            "wrong_feedback_error_V":neg,"channel_B_missing_U6_BOM_not_substituted":True,
            "actual_TL074PW_grade_and_next_stage_response_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        import scripts.check_len_lfo_analog_threshold as dc_worker
        dc_worker.PROBES=DC_PROBES;print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source and model")
