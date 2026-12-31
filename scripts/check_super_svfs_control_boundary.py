"""Channel A visible CV rectifying control; currents/drop/state explicitly imposed."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("minusA","ampA","minusB","ampB","control")
CURRENTS=(-60e-6,0.,60e-6)
LOADS=(2000,5000,10000)
DROP=.65
LIMIT=.01
BOUND=8.

def reference(iminus,iplus):
    a=-100000*iminus;current=iplus-iminus
    mode="D6_imposed"if current>=0 else "D8_imposed"
    control=0. if current>=0 else -30000*current
    b=-DROP if current>=0 else control+DROP
    return mode,(0.,a,0.,b,control)

def deck(model,iminus,iplus,load,wrong=False):
    mode,_=reference(iminus,iplus)
    rows=["Original visible SVFs conditional precision clamp",f"Iminus 0 minusA {iminus:.17g}",f"Iplus 0 minusB {iplus:.17g}",
          "RfeedbackA ampA minusA 100k","Rbetween ampA minusB 100k",f"RfeedbackB control minusB {'60k'if wrong else '30k'}",
          "Vplus vp 0 12","Vminus vn 0 -12","XampA 0 minusA vp vn ampA TL074","XampB 0 minusB vp vn ampB TL074",
          f"Rcontrol1 control 0 {load}",f"Rcontrol2 control 0 {load}"]
    rows.append(f"VforceD6 minusB ampB {DROP}"if mode=="D6_imposed"else f"VforceD8 ampB control {DROP}")
    return [*rows,*model.strip().splitlines(),".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_control_boundary","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074):
    t=visual(directory)
    if t["visible_channels"]["A"]["CV_diodes"]!=["D6","D8"]or t["visible_topology_values"]["CV_feedback_ohm"]!=30000:raise ValueError("Original visible clamp differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for im,ip,l in itertools.product(CURRENTS,CURRENTS,LOADS):
        mode,want=reference(im,ip);o=run(deck(model,im,ip,l));err=float(max(abs(np.asarray(o["values"])-want)))
        nominal_gain=want[4]/-.033;guard=not -100<=nominal_gain<=20
        over=max(abs(want[1]),abs(want[3]))>BOUND
        rows.append({"forced_CVA_minus_plus_A":[im,ip],"forced_each_control_load_ohm":l,"imposed_diode_state":mode,
                     "actual_V":o["values"],"independent_V":want,"max_error_V":err,"nominal_gain_dB":nominal_gain,
                     "nominal_gain_range_exceeded":guard,"ideal_linear_interval_exceeded":over,
                     "conditional_linear_comparison_pass":err<=LIMIT and not over,"pass":err<=LIMIT and not over and not guard})
    c=(60e-6,0.,5000);_,want=reference(*c[:2]);wrong=run(deck(model,*c,wrong=True));neg=float(max(abs(np.asarray(wrong["values"])-want)))
    if neg<1:raise ValueError("Wrong 30k clamp feedback escaped")
    return {"scope":"original_visible_SVFs_channel_A_conditional_translated_TL074_precision_clamp",
            "model_sha256":TL074_SHA,"limit_V":LIMIT,"linear_interval_abs_V":BOUND,"probes":PROBES,"forced_drop_V_not_device_model":DROP,
            "cases":len(rows),"conditional_linear_passes":sum(v["conditional_linear_comparison_pass"]for v in rows),
            "passes":sum(v["pass"]for v in rows),"rows":rows,"wrong_feedback_error_V":neg,
            "actual_1N4148WS_D6_D8_control_load_and_V2164_gain_law_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source and vendor model")
