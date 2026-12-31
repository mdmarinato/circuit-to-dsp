"""Original first and second folded collector-current transfer, not a BJT model."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
STAGES={"first":(120000,"TL074"),"second":(200000,"TL072")}
CURRENTS=(-60e-6,-40e-6,-20e-6,0.,20e-6,40e-6,60e-6)
PROBES=("collector","minus","amp")
LIMIT=.01
BOUND=8.

def deck(model,stage,current,wrong=False):
    r,part=STAGES[stage]
    late=(
        ["Cinter amp postcap 680n","RtoBase postcap base 27k","RbaseReturn base 0 68k"]if stage=="first"else
        ["Rseries amp postseries 1k","Cout postseries output 10u","Rreturn output 0 100k"])
    return ["Original folded collector-current diagnostic",f"Iforced 0 collector {current:.17g}","Rin collector minus 10k",
            f"Rfeedback amp minus {r*(2 if wrong else 1)}","Vplus vp 0 12","Vminus vn 0 -12",
            f"Xamp 0 minus vp vn amp {part}",*late,*model.strip().splitlines(),".op",".end"]

def reference(stage,current):
    return np.asarray((current*10000,0.,-current*STAGES[stage][0]))

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_len_wavefolder_v1_collector_dc","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074,tl072):
    topology(directory)
    models={"first":translate_linear_poly(model_bytes(tl074,TL074_SHA)),"second":translate_linear_poly(model_bytes(tl072,TL072_SHA))}
    rows=[]
    for stage,current in itertools.product(STAGES,CURRENTS):
        o=run(deck(models[stage],stage,current));want=reference(stage,current);e=float(max(abs(np.asarray(o["values"])-want)))
        guard=abs(want[2])>BOUND
        rows.append({"stage":stage,"forced_collector_current_A":current,"actual_V":o["values"],"independent_V":want.tolist(),
                     "max_error_V":e,"requested_ideal_output_exceeds_linear_interval":bool(guard),"pass":not guard and e<=LIMIT,"warnings":o["warnings"]})
    wrong=run(deck(models["first"],"first",20e-6,True));neg=float(max(abs(np.asarray(wrong["values"])-reference("first",20e-6))))
    if neg<=LIMIT:raise ValueError("Wrong collector feedback resistor escaped comparison")
    return {"scope":"actual_translated_original_v1_TL074_TL072_forced_collector_current_DC_transfer","TL074_sha256":TL074_SHA,"TL072_sha256":TL072_SHA,
            "probes":PROBES,"linear_output_interval_abs_V":BOUND,"limit_V":LIMIT,"rows":rows,"cases":len(rows),"passes":sum(v["pass"]for v in rows),
            "original_BJT_collector_current_forced_not_generated":True,"wrong_feedback_resistor_max_difference_V":neg,
            "actual_BJT_base_emitter_collector_behavior_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074 and a.tl072:print(json.dumps(measure(a.directory,a.tl074,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory and both vendor models")
