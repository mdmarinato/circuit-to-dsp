"""Original emitter resistor/rail KCL with independently imposed terminal voltages."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts import check_len_lfo_analog_threshold as worker
VOLTS=(-9.,-3.,0.,3.,9.)
PROBES=("ep","en","i(vplus)","i(vminus)","i(vpforce)","i(vnforce)")
LIMIT=1e-10

def deck(ep,en,wrong=False):
    return ["Forced original shared-base pair emitter resistor ports",
            "Vplus vp 0 12","Vminus vn 0 -12",f"Vpforce ep 0 {ep}",f"Vnforce en 0 {en}",
            f"Rp vp ep {'30k' if wrong else '15k'}","Rn en vn 15k",".op",".end"]

def reference(ep,en):
    ip=(12-ep)/15000;inn=(en+12)/15000
    return (ep,en,-ip,inn,ip,-inn)

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_len_wavefolder_v1_emitter_ports","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    t=topology(directory)
    if len(t["two_stage_channel_topology"])!=2:raise ValueError("Source channel count differs")
    rows=[]
    for ep,en in itertools.product(VOLTS,repeat=2):
        result=run(deck(ep,en));want=reference(ep,en);err=float(max(abs(np.asarray(result["values"])-want)))
        rows.append({"forced_emitter_volts":[ep,en],"actual":result["values"],"independent":want,"max_error":err,"pass":err<=LIMIT})
    wrong=run(deck(0.,0.,True));neg=float(max(abs(np.asarray(wrong["values"])-reference(0.,0.))))
    if neg<=LIMIT:raise ValueError("Wrong emitter resistor escaped")
    return {"scope":"actual_original_15k_emitter_resistor_KCL_for_all_four_identical_pairs",
            "probes":PROBES,"limit":LIMIT,"observations":len(rows)*len(PROBES),"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "rows":rows,"wrong_resistor_error_A":neg,"forced_emitter_terminal_voltages_not_generated":True,
            "actual_BJT_bias_and_pair_loading_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source directory")
