"""Join visible panel and control routes without inventing diode/device physics."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_panel_cv import deck as panel,reference as panel_ref,STIMULI,FRACTIONS
from scripts.check_super_svfs_control_boundary import deck as control,reference as control_ref,BOUND,LIMIT
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("minusA","ampA","minusB","ampB","control","cvw","freqw")
CONTROL_LOAD=5000

def reference(d,a,fc,ff):
    w,fw,ip,im=panel_ref(d,a,fc,ff)
    mode,v=control_ref(im,ip)
    return mode,(*v,w,fw),(im,ip)

def joint(model,d,a,fc,ff):
    mode,want,currents=reference(d,a,fc,ff)
    panel_lines=[s.replace("plusport","minusB").replace("minusport","minusA")for s in panel(d,a,fc,ff)[1:-2]
                 if not s.startswith(("Vplusport ","Vminusport "))]
    control_lines=[s for s in control(model,*currents,CONTROL_LOAD)[1:-2]if not s.startswith(("Iminus ","Iplus "))]
    return ["Original visible SVFs joint panel and conditional precision clamp",*panel_lines,*control_lines,".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_panel_control_joint","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074):
    visual(directory);model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for (d,a),fc,ff in itertools.product(STIMULI,FRACTIONS,FRACTIONS):
        mode,want,currents=reference(d,a,fc,ff);o=run(joint(model,d,a,fc,ff));err=float(max(abs(np.asarray(o["values"])-want)))
        nominal_gain=want[4]/-.033;guard=not -100<=nominal_gain<=20;over=max(abs(want[1]),abs(want[3]))>BOUND
        rows.append({"forced_direct_and_attenuated_CV_V":[d,a],"conditional_CV_and_FREQ_electrical_fraction":[fc,ff],
                     "ideal_panel_summing_currents_A":currents,"imposed_diode_state":mode,"actual_V":o["values"],"independent_V":want,
                     "max_error_V":err,"nominal_gain_db":nominal_gain,"nominal_gain_range_exceeded":guard,"ideal_linear_interval_exceeded":over,
                     "conditional_linear_comparison_pass":err<=LIMIT and not over,"pass":err<=LIMIT and not over and not guard})
    return {"scope":"joint_visible_original_panel_and_translated_TL074_conditional_control_with_forced_reference",
            "model_sha256":TL074_SHA,"probes":PROBES,"limit_V":LIMIT,"linear_interval_abs_V":BOUND,
            "forced_V2164_control_resistance_each_ohm":CONTROL_LOAD,"forced_reference_V":-10,"rows":rows,
            "cases":len(rows),"conditional_linear_passes":sum(v["conditional_linear_comparison_pass"]for v in rows),
            "passes":sum(v["pass"]for v in rows),"actual_LM4040_D6_D8_V2164_gain_and_pot_angle_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source and model")
