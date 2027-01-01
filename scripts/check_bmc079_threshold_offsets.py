"""Original dual threshold branches, separate documented rail variants."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="140350c93f862b306550ab437f4b11f06c32b9d80dbad7c23cef023b1434ccf1"
CONFIGS=((12.,1000000.),(15.,1000000.),(15.,1200000.),(15.,1500000.))
FRACTIONS=((0.,0.),(.25,.25),(.5,.5),(.75,.75),(1.,1.),(.25,.75),(.75,.25))
BUFFERS=(-5.,0.,5.)
PROBES=("rise","fall")
LIMIT=1e-10


def reference(rail,rrail,buffer,fractions):
    return [(buffer*rrail+sign*rail*(220+100000*f))/(rrail+220+100000*f)
            for sign,f in zip((-1,1),fractions)]


def deck(rail,rrail,buffer,fractions,*,mutant=False):
    lines=["Original conditional dual threshold offsets",f"Vbuf buffer 0 {buffer:.17g}",
           f"Vn vn 0 {-rail:.17g}",f"Vp vp 0 {rail:.17g}"]
    for node,f,side in zip(PROBES,fractions,("vn","vp")):
        if mutant and node=="rise":side="vp"
        lines +=[f"Rpath{node} buffer {node} {220+100000*f:.17g}",
                 f"Rrail{node} {node} {side} {rrail:.17g}"]
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc079_threshold_offsets","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc079-intake-748.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source evidence differs")
    rows=[]
    for (rail,rrail),f,buffer in itertools.product(CONFIGS,FRACTIONS,BUFFERS):
        want=reference(rail,rrail,buffer,f);actual=run(deck(rail,rrail,buffer,f))
        error=max(abs(a-b)for a,b in zip(want,actual))
        rows.append({"forced_rail_v":rail,"rail_resistor_ohm":rrail,"hypothetical_buffer_v":buffer,
                     "electrical_fractions":f,"expected":want,"actual":actual,"max_error_v":error,
                     "ordered_thresholds":actual[0]<buffer<actual[1],"pass":error<=LIMIT and actual[0]<buffer<actual[1]})
    expected=reference(12.,1000000.,0.,(.5,.5));actual=run(deck(12.,1000000.,0.,(.5,.5),mutant=True))
    error=abs(actual[0]-expected[0])
    if error<=LIMIT:raise ValueError("Both positive rails mutation escaped")
    return {"scope":"BMC079_nominal_dual_threshold_rheostat_offsets_forced_buffer",
            "prior_receipt_sha256":PRIOR,"probes":PROBES,"limit_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"wrong_rail_error_v":error,
            "actual_dual_gang_matching_and_taper_qualified":False,
            "actual_comparator_and_gate_timing_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
