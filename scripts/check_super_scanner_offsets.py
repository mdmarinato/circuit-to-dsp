"""Original five-resistor offset ladder and four conditional voltage followers."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_visual_ledger import measure as ledger
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=tuple(f"{n}{i}"for n in ("tap","next")for i in range(1,5))
LIMIT=.01

def deck(model,vref,last,diode_current,wrong=False):
    r=["Conditional SCANNER offset ladder",f"Vref ref 0 {vref}","Vplus vp 0 12","Vminus vn 0 -12",f"Vlast last 0 {last}"]
    nodes=("ref","tap1","tap2","tap3","tap4","0")
    for i,(a,b)in enumerate(zip(nodes,nodes[1:]),1):r.append(f"Rladder{i} {a} {b} {'200k' if wrong and i==1 else '100k'}")
    for i in range(1,5):
        r.append(f"Xbuffer{i} tap{i} next{i} vp vn next{i} TL074")
        if i>1:r.append(f"Rlast{i} next{i} last 20k") # visual top NEXT is NC
        r.append(f"Idiode{i} 0 next{i} {diode_current:.17g}")
    return [*r,*model.strip().splitlines(),".op",".end"]

def reference(vref):
    taps=tuple(vref*i/5 for i in (4,3,2,1))
    return (*taps,*taps)

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_scanner_offsets","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074):
    ledger(directory);model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for v,last,i in itertools.product((4.9,5.,5.1),(-2.,0.,2.),(0.,50e-6)):
        actual=run(deck(model,v,last,i));want=reference(v);err=float(max(abs(np.asarray(actual["values"])-want)))
        rows.append({"forced_reference_V":v,"forced_neighbor_LAST_terminal_V":last,"forced_D7_current_A":i,
                     "actual_V":actual["values"],"independent_V":want,"max_error_V":err,"pass":err<=LIMIT})
    wrong=run(deck(model,5.,0.,0.,True));neg=float(max(abs(np.asarray(wrong["values"])-reference(5.))))
    if neg<=LIMIT:raise ValueError("Wrong ladder resistor escaped")
    return {"scope":"conditional_original_offset_ladder_and_translated_TL074_family_followers_DC","model_sha256":TL074_SHA,
            "probes":PROBES,"limit_V":LIMIT,"cases":len(rows),"observations":len(rows)*len(PROBES),"passes":sum(x["pass"]for x in rows),
            "rows":rows,"wrong_ladder_resistor_error_V":neg,"top_NEXT_no_neighbor_LAST_load":True,
            "actual_LM4040_supply_TL074PW_grade_and_D7_current_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact directory and TL074 model")
