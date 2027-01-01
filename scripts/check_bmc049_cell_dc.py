"""Conditional ideal one-cell source/load DC diagnostic for visible BMC049 topology."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="5a77e5093340d0d054d91da1ed95d8559a84d452487245c69e1c3053d94bcf3a"
FRACTIONS=(0.,.25,.5,.75,1.)
SOURCE_R=(0.,1000.,10000.)
INPUTS=(-5.,1.,5.)
PROBES=("terminal","wiper","cell","i(vbus)")
A=1e6
LIMIT=3e-5

def deck(f,rs,v,wrong=False):
    return ["Visible BMC049 single-cell conditional ideal topology",
            f"Vstim stim 0 {v:.17g}",segment("source","stim","terminal",rs),
            segment("top","terminal","wiper",100000*(1-f)),segment("bottom","wiper","0",100000*f),
            "Rin terminal minus 200k","Rfb cell minus "+("100k" if wrong else "200k"),
            f"Ecell cell 0 wiper minus {A:.17g}","Rfeed cell bus 100k","Vbus bus 0 0",".op",".end"]

def reference(f,rs,v):
    terminal=v/(1+rs*(1/100000+(1-f)/200000))
    wiper=terminal*f
    cell=2*wiper-terminal
    return [terminal,wiper,cell,cell/100000]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc049_cell_dc","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure():
    raw=(ROOT/"database/source-revision-audits/bmc049-intake-689.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact source boundary receipt differs")
    rows=[]
    for f,rs,v in itertools.product(FRACTIONS,SOURCE_R,INPUTS):
        want=reference(f,rs,v);actual=run(deck(f,rs,v))
        err=float(max(abs(np.asarray(actual)-want)))
        rows.append({"electrical_fraction_from_ground":f,"hypothetical_source_resistance_ohm":rs,
                     "forced_source_V":v,"ideal":want,"measured":actual,"max_error":err,"pass":err<=LIMIT})
    x=run(deck(0.,1000.,5.,wrong=True))
    neg=float(max(abs(np.asarray(x)-reference(0.,1000.,5.))))
    if neg<=LIMIT:raise ValueError("Wrong feedback escaped")
    return {"scope":"BMC049_visible_single_cell_conditional_ideal_DC","prior_receipt_sha256":PRIOR,
            "probes":PROBES,"hypothetical_opamp_open_loop_gain":A,"limit":LIMIT,"cases":len(rows),
            "passes":sum(r["pass"] for r in rows),"rows":rows,"wrong_feedback_error":neg,
            "physical_pot_orientation_and_device_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
