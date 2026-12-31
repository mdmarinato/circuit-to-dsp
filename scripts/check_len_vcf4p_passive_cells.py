"""Original SSI2140 resistive four-input/feedback network with forced ports."""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts import check_len_lfo_analog_threshold as dc_worker

# Explicit disjoint diagnostic voltages; no synthesized oscillator or filter output.
STIMULI=((1.,0.,0.,0.,0.),(-1.,.5,-.4,.3,-.2),(.75,-.8,.9,-.6,.2),(0.,-.9,.2,.8,-.7))
Q_INJECTION=(-50e-6,0.,50e-6)
NODES=("divider","qinput","cellc","cellb","cella","celld")
LIMIT=1e-10


def edges(wrong=False):
    return (("drive","divider",36000),("divider","qinput",24000),("qinput","0",1000),
            ("divider","cellc",10000),("cellc","0",200),("cellc","outc",10000),
            ("outc","cellb",10000),("cellb","0",200),("cellb","outb",10000),
            ("outb","cella",10000),("cella","0",200),("cella","outa",10000),
            ("outa","celld",10000),("celld","0",2000 if wrong else 200),("celld","outd",10000))


def deck(stim,q,wrong=False):
    lines=["Original VCF-4P resistor network forced chip boundaries"]
    for i,k in enumerate(("drive","outc","outb","outa","outd")):
        lines.append(f"V{i} {k} 0 {stim[i]:.17g}")
    for i,(a,b,r) in enumerate(edges(wrong)):lines.append(f"R{i} {a} {b} {r}")
    lines.extend([f"Iforced 0 cellc {q:.17g}",".op",".end"])
    return lines


def reference(stim,q):
    known=dict(zip(("drive","outc","outb","outa","outd"),stim));known["0"]=0.
    i={n:k for k,n in enumerate(NODES)};g=np.zeros((len(i),len(i)));rhs=np.zeros(len(i))
    for a,b,r in edges():
        for x,y in ((a,b),(b,a)):
            if x not in i:continue
            j=i[x];g[j,j]+=1/r
            if y in i:g[j,i[y]]-=1/r
            else:rhs[j]+=known[y]/r
    rhs[i["cellc"]]+=q
    return np.linalg.solve(g,rhs)


def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf4p_passive_cells","--worker"],input=json.dumps(lines),
                     text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)["values"]


def measure(directory):
    topology(directory);rows=[]
    for stim,q in itertools.product(STIMULI,Q_INJECTION):
        actual=run(deck(stim,q));want=reference(stim,q)
        err=float(max(abs(np.asarray(actual)-want)))
        rows.append({"forced_voltage_V":stim,"conditional_Q_output_injection_A":q,
                     "actual_V":actual,"independent_KCL_V":want.tolist(),"max_error_V":err,"pass":err<=LIMIT})
    args=(STIMULI[-1],Q_INJECTION[-1])
    wrong=float(max(abs(np.asarray(run(deck(*args,wrong=True)))-reference(*args))))
    if wrong<=LIMIT:raise ValueError("Wrong cell-ground resistor escaped check.")
    return {"scope":"actual_original_resistive_cell_input_and_feedback_network_forced_DCs",
        "source_cell_order":["C","B","A","D"],"probes":NODES,"limit_v":LIMIT,"rows":rows,
        "observations":sum(len(v["actual_V"])for v in rows),"cases_passed":sum(v["pass"] for v in rows),
        "wrong_cell_D_ground_resistor_max_error_V":wrong,"Q_injection_actual_device_current":False,
        "SSI2140_input_loading_model_included":False,"actual_filter_dynamics_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=NODES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source directory")
